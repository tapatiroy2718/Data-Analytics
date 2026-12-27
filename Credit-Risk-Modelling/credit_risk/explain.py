"""Score one applicant and list the factors behind the score."""
import json
from dataclasses import asdict, dataclass

import joblib
import numpy as np
import pandas as pd
import shap

from .features import FEATURES, LABELS, ROOT


@dataclass
class Factor:
    feature: str
    label: str
    value: str
    direction: str  # "raises" or "lowers" the risk
    impact: float   # SHAP value in log-odds


@dataclass
class Decision:
    pd_pct: float
    band: str
    loan_amount: int
    factors: list

    def to_prompt(self) -> str:
        d = asdict(self)
        for f in d["factors"]:
            f.pop("feature"), f.pop("impact")
        return json.dumps(d, indent=2)


def show(feature, v) -> str:
    if feature in ("person_income", "loan_amnt"):
        return f"{v:,.0f}"
    if feature == "loan_percent_income":
        return f"{v * 100:.0f}%"
    if feature == "emp_missing":
        return "yes" if v else "no"
    if feature in ("person_emp_length", "cb_person_cred_hist_length"):
        return "not given" if pd.isna(v) else f"{v:.0f} years"
    return {"Y": "yes", "N": "no", "DEBTCONSOLIDATION": "debt consolidation", "HOMEIMPROVEMENT": "home improvement"}.get(v, str(v).lower())


class Scorer:
    def __init__(self, path=ROOT / "model" / "pd_model.joblib"):
        art = joblib.load(path)
        self.pipe, self.approve_below, self.decline_from = art["pipeline"], art["approve_below"], art["decline_from"]
        self.pre, self.model = self.pipe.named_steps["pre"], self.pipe.named_steps["model"]
        self.explainer = shap.TreeExplainer(self.model)
        names = self.pre.get_feature_names_out()
        # map each encoded column (cat__loan_intent_MEDICAL) back to its source feature
        self.source = [next(f for f in sorted(FEATURES, key=len, reverse=True) if n.split("__", 1)[1].startswith(f)) for n in names]

    def shap_by_feature(self, X: pd.DataFrame) -> pd.DataFrame:
        s = pd.DataFrame(self.explainer.shap_values(self.pre.transform(X[FEATURES])), columns=self.source, index=X.index)
        return s.T.groupby(level=0).sum().T[FEATURES]

    def band(self, p: float) -> str:
        return "approve" if p < self.approve_below else "decline" if p >= self.decline_from else "review"

    def decide(self, row: pd.Series, top=5) -> Decision:
        X = pd.DataFrame([row])[FEATURES].infer_objects()
        p = float(self.pipe.predict_proba(X)[0, 1])
        s = self.shap_by_feature(X).iloc[0]
        order = s.abs().sort_values(ascending=False).index[:top]
        factors = [Factor(f, LABELS[f], show(f, X.iloc[0][f]), "raises" if s[f] > 0 else "lowers", round(float(s[f]), 3)) for f in order]
        return Decision(round(p * 100, 1), self.band(p), int(row["loan_amnt"]), factors)
