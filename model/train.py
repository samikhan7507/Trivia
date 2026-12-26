"""python model/train.py [--data real.csv] [--quick]
A real CSV needs the 11 input columns plus triage_level (0 = non-urgent ... 3 = resuscitation)."""
import argparse, json, pickle, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

from model.training import config as C
from model.training.data_generator import generate_dataset
from model.training.features import ALL_FEATURES, CATEGORICAL_FEATURES, NUMERIC_FEATURES, add_derived
from model.training.decision import decide

engineer_features = add_derived


def _pre():
    return ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUMERIC_FEATURES),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore", sparse_output=False)), CATEGORICAL_FEATURES),
    ], verbose_feature_names_out=False)


def under_triage(y, p):
    return float(np.mean(np.asarray(p) < np.asarray(y)))


def train(n_samples=C.N_SAMPLES, n_estimators=200, cv_folds=5, make_plots=True, seed=C.SEED,
          verbose=True, data=None) -> dict:
    for d in (C.RAW_DATA_PATH.parent, C.PROC_DATA_PATH.parent, C.ARTIFACT_DIR, C.ASSETS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(data) if data else generate_dataset(n_samples, seed)
    df = add_derived(raw)
    df.to_csv(C.PROC_DATA_PATH, index=False)
    X, y = df[ALL_FEATURES], df.triage_level.astype(int)
    X_dev, X_te, y_dev, y_te = train_test_split(X, y, test_size=.2, stratify=y, random_state=seed)
    X_tr, X_va, y_tr, y_va = train_test_split(X_dev, y_dev, test_size=.2, stratify=y_dev, random_state=seed)
    models = {
        "Baseline": DummyClassifier(strategy="prior"),
        "Logistic regression": LogisticRegression(max_iter=3000, class_weight="balanced"),
        "Random forest": RandomForestClassifier(n_estimators, min_samples_leaf=3, class_weight="balanced",
                                                random_state=seed, n_jobs=1),
        "Gradient boosting": HistGradientBoostingClassifier(max_iter=n_estimators, learning_rate=.05,
                                                            max_leaf_nodes=15, random_state=seed),
    }
    scores = {k: round(float(cross_val_score(make_pipeline(_pre(), m), X_tr, y_tr, cv=cv_folds,
                                             scoring="f1_macro").mean()), 4) for k, m in models.items()}
    best = max(scores, key=scores.get)   # chosen by cross-validation, never by the test set
    pre = _pre().fit(X_tr)
    model = CalibratedClassifierCV(models[best], method="sigmoid", cv=3).fit(pre.transform(X_tr), y_tr)
    # decision threshold: highest one that keeps validation under-triage within 5%
    pv = model.predict_proba(pre.transform(X_va))
    grid = [.5, .45, .4, .35, .3, .25, .2]
    thr = next((t for t in grid if under_triage(y_va, decide(pv, t)) <= .05), grid[-1])
    p = model.predict_proba(pre.transform(X_te))
    pred = decide(p, thr)
    onehot = np.eye(4)[y_te]
    conf, hit = p.max(1), p.argmax(1) == y_te.to_numpy()
    bins = np.clip((conf*10).astype(int), 0, 9)
    metrics = {
        "model_type": best, "comparison_cv_macro_f1": scores, "threshold": thr,
        "accuracy": round(accuracy_score(y_te, pred), 4),
        "macro_f1": round(f1_score(y_te, pred, average="macro"), 4),
        "under_triage": round(under_triage(y_te, pred), 4),
        "under_triage_without_threshold": round(under_triage(y_te, p.argmax(1)), 4),
        "over_triage": round(float(np.mean(pred > y_te)), 4),
        "brier": round(float(((p-onehot)**2).sum(1).mean()), 4),
        "roc_auc_ovr": round(roc_auc_score(y_te, p, multi_class="ovr"), 4),
        "reliability": [{"confidence": round(float(conf[bins == b].mean()), 3),
                         "accuracy": round(float(hit[bins == b].mean()), 3), "n": int((bins == b).sum())}
                        for b in range(10) if (bins == b).any()],
        "confusion_matrix": confusion_matrix(y_te, pred, labels=[0,1,2,3]).tolist(),
        "classification_report": classification_report(y_te, pred, labels=[0,1,2,3], target_names=C.LEVEL_NAMES,
                                                       output_dict=True, zero_division=0),
        "n_train": len(X_tr), "n_test": len(X_te), "data_source": "file" if data else "synthetic",
        "sklearn_version": sklearn.__version__,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    # training distribution, used by the drift check
    ref = {}
    for c in ["age","heart_rate","systolic_bp","temperature","respiratory_rate","oxygen_saturation"]:
        v = X_tr[c].dropna()
        edges = np.unique(np.quantile(v, [.2,.4,.6,.8]))
        ref[c] = {"edges": edges.tolist(), "share": (np.bincount(np.digitize(v, edges), minlength=len(edges)+1)/len(v)).tolist()}
    metrics["drift_reference"] = ref
    bundle = {"model": model, "feature_names": list(pre.get_feature_names_out()), "threshold": thr}
    for name, obj in [("triage_model.pkl", bundle), ("preprocessor.pkl", pre),
                      ("label_encoder.pkl", LabelEncoder().fit([0,1,2,3]))]:
        (C.ARTIFACT_DIR / name).write_bytes(pickle.dumps(obj))
    (C.ASSETS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    try:  # optional experiment tracking
        import mlflow
        with mlflow.start_run():
            mlflow.log_params({"model": best, "threshold": thr})
            mlflow.log_metrics({k: metrics[k] for k in ("accuracy","macro_f1","under_triage","brier")})
    except ImportError:
        pass
    if verbose:
        print(json.dumps({k: metrics[k] for k in ("comparison_cv_macro_f1","model_type","threshold","accuracy",
              "macro_f1","under_triage_without_threshold","under_triage","over_triage","brier")}))
    return metrics


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--data"); a.add_argument("--quick", action="store_true")
    o = a.parse_args()
    train(1500, 60, 3, data=o.data) if o.quick else train(data=o.data)
