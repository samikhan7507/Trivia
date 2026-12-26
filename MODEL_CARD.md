# Model card
**Use:** learning and portfolio demo for adult triage. Not for clinical use.
**Data:** synthetic (hidden illness severity, noisy point-score label). Results say nothing about real patients.
**Model:** Gradient boosting, sigmoid calibration, decision threshold 0.3 chosen on validation data.
**Test results:** accuracy 0.6567, macro F1 0.6686, under-triage 0.0433 (was 0.1633 without the threshold), over-triage 0.3, Brier 0.3548.
**Trade-off:** fewer missed sick patients costs more over-calls.
**Limits:** no fairness audit (no sex or ethnicity data); safety rules are not clinically validated.
**Explanations:** exact Shapley values against one normal baseline. They describe the model, not medicine.
**Monitoring:** PSI drift check on the admin page.
**Real data:** `python model/train.py --data file.csv` (the 11 input columns plus `triage_level` 0-3). Follow the data licence; do not upload restricted data such as MIMIC to online services.
