"""Population Stability Index of recent inputs against the training data. Above 0.2 = worth checking."""
import json

import numpy as np

from backend.core.config import METRICS_PATH


def drift(rows: list) -> dict:
    if len(rows) < 50 or not METRICS_PATH.exists():
        return {}
    out = {}
    for name, ref in json.loads(METRICS_PATH.read_text()).get("drift_reference", {}).items():
        now = np.bincount(np.digitize([r[name] for r in rows], ref["edges"]), minlength=len(ref["share"])) / len(rows)
        a, b = np.clip(now, 1e-4, None), np.clip(ref["share"], 1e-4, None)
        out[name] = round(float(np.sum((a - b) * np.log(a / b))), 3)
    return out
