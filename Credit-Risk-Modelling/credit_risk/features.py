"""Data cleaning and model pipeline, shared by the notebook, the tests and the app."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
TARGET = "loan_status"

# The production model leaves out:
#   loan_grade, loan_int_rate  -> the lender's own risk view (leakage if the goal is to replace manual grading)
#   person_age                 -> a protected characteristic
CAT = ["person_home_ownership", "loan_intent", "cb_person_default_on_file"]
NUM = ["person_income", "person_emp_length", "emp_missing", "loan_amnt", "loan_percent_income", "cb_person_cred_hist_length"]
FEATURES = CAT + NUM

LABELS = {
    "person_home_ownership": "home ownership", "loan_intent": "loan purpose", "cb_person_default_on_file": "previous default on file",
    "person_income": "annual income", "person_emp_length": "years in current employment", "emp_missing": "employment length not given",
    "loan_amnt": "loan amount", "loan_percent_income": "loan as a share of income", "cb_person_cred_hist_length": "length of credit history",
    "loan_grade": "lender grade", "loan_int_rate": "interest rate", "person_age": "age"}


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Rule-based cleaning only. Anything learned from data (medians, scaling) lives in the pipeline."""
    d = raw.drop_duplicates()
    d = d[(d.person_age <= 100) & ((d.person_emp_length <= 60) | d.person_emp_length.isna())].copy()
    d["emp_missing"] = d.person_emp_length.isna().astype(int)
    return d.reset_index(drop=True)


def load() -> pd.DataFrame:
    return clean(pd.read_csv(ROOT / "data" / "credit_risk_dataset.csv"))


class GradeRateImputer:
    """Fill a missing interest rate with the median of its grade, learned on training rows only."""

    def fit(self, X, y=None):
        self.medians_ = X.groupby("loan_grade").loan_int_rate.median()
        self.overall_ = X.loan_int_rate.median()
        return self

    def transform(self, X):
        X = X.copy()
        X["loan_int_rate"] = X.loan_int_rate.fillna(X.loan_grade.map(self.medians_)).fillna(self.overall_)
        return X

    def fit_transform(self, X, y=None):
        return self.fit(X, y).transform(X)


def make_pipeline(model, cat=CAT, num=NUM) -> Pipeline:
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), list(cat)),
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), list(num))])
    steps = [("pre", pre), ("model", model)]
    return Pipeline([("rate", GradeRateImputer())] + steps if "loan_int_rate" in num else steps)


def psi(expected, actual, bins=10) -> float:
    """Population Stability Index. Under 0.1 means the two score distributions are similar."""
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.clip(np.histogram(expected, edges)[0] / len(expected), 1e-6, None)
    a = np.clip(np.histogram(actual, edges)[0] / len(actual), 1e-6, None)
    return float(np.sum((a - e) * np.log(a / e)))
