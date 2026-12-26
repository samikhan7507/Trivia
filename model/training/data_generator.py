"""Synthetic adult patients. Vitals come from hidden illness severities; the label is a noisy clinical
point score, so classes overlap. Still synthetic: replace with real data via `train.py --data`."""
import numpy as np
import pandas as pd

CC = ["chest_pain","shortness_of_breath","abdominal_pain","headache","fever","trauma","dizziness","syncope",
      "palpitations","back_pain","nausea_vomiting","laceration","fracture","allergic_reaction","altered_mental_status"]
RISK = {"chest_pain":1.5,"shortness_of_breath":1.5,"altered_mental_status":1.5,"syncope":1,"trauma":.5,"allergic_reaction":.5}


def generate_dataset(n: int = 6000, seed: int = 42) -> pd.DataFrame:
    r = np.random.default_rng(seed)
    sev = lambda: r.beta(.5, 3.5, n)          # most people are fine, a few are very sick
    resp, circ, infx, neuro = sev(), sev(), sev(), sev()
    N = lambda m, s: r.normal(m, s, n)
    d = pd.DataFrame({
        "age": r.integers(18, 95, n),
        "heart_rate": np.clip(N(78,11)+60*circ+25*infx, 30, 220).round(),
        "systolic_bp": np.clip(N(124,15)-55*circ+r.choice([0,70],n,p=[.97,.03]), 55, 240).round(),
        "temperature": np.clip(N(36.8,.4)+3*infx-r.choice([0,3],n,p=[.98,.02]), 35, 41.5).round(1),
        "respiratory_rate": np.clip(N(16,2.5)+20*resp+6*infx, 8, 50).round(),
        "oxygen_saturation": np.clip(N(98,1.2)-20*resp, 70, 100).round(),
        "pain_scale": np.clip(N(3,2.5), 0, 10).round(),
        "chief_complaint": r.choice(CC, n),
    })
    d["diastolic_bp"] = np.minimum((d.systolic_bp*N(.64,.05)).round(), d.systolic_bp-10)
    d["consciousness"] = np.select([neuro>.75, neuro>.6, neuro>.42], ["unresponsive","pain_response","verbal"], "alert")
    d["arrival_mode"] = np.where(r.random(n) < .1+(resp+circ+neuro)/3, "ambulance", "walk_in")
    d.loc[r.random(n)<.02, "arrival_mode"] = "police"
    d.loc[r.random(n)<.02, "arrival_mode"] = "helicopter"
    s = (2*(d.oxygen_saturation<94)+3*(d.oxygen_saturation<88)+2*(d.systolic_bp<95)+3*(d.systolic_bp<80)
         +2*(d.systolic_bp>200)+1*(d.heart_rate>105)+2*(d.heart_rate>130)+1*(d.respiratory_rate>21)
         +2*(d.respiratory_rate>28)+1*(d.temperature>38.3)+2*((d.temperature>40)|(d.temperature<35.3))
         +d.consciousness.map({"alert":0,"verbal":2,"pain_response":5,"unresponsive":8})
         +d.chief_complaint.map(RISK).fillna(0)+1*(d.age>70)+1*(d.pain_scale>6)) + N(0,.7)
    d["triage_level"] = np.digitize(s, [1.6, 4, 7.5])
    for c in ["temperature","diastolic_bp","pain_scale"]:
        d.loc[r.random(n)<.03, c] = np.nan
    return d
