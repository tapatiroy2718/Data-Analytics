import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from credit_risk.explain import Scorer
from credit_risk.features import FEATURES, load


@pytest.fixture(scope="module")
def parts():
    d = load()
    _, test = train_test_split(d, test_size=.2, stratify=d.loan_status, random_state=42)
    return Scorer(), d, test


def test_cleaning(parts):
    _, d, _ = parts
    assert len(d) == 32409 and d.person_age.max() <= 100 and not d.drop(columns="emp_missing").duplicated().any()


def test_no_leakage_or_protected_inputs():
    assert not {"loan_grade", "loan_int_rate", "person_age"} & set(FEATURES)


def test_auc_on_unseen_loans(parts):
    s, _, test = parts
    assert roc_auc_score(test.loan_status, s.pipe.predict_proba(test[FEATURES])[:, 1]) > .89


def test_shap_adds_up_to_the_score(parts):
    s, _, test = parts
    x = test.head(50)
    total = s.shap_by_feature(x).sum(axis=1) + float(np.ravel(s.explainer.expected_value)[0])
    p = s.pipe.predict_proba(x[FEATURES])[:, 1]
    assert np.allclose(total, np.log(p / (1 - p)), atol=1e-4)


def test_missing_employment_is_scored(parts):
    s, d, _ = parts
    assert 0 <= s.decide(d[d.emp_missing == 1].iloc[0]).pd_pct <= 100


def test_loan_above_30_percent_of_income_is_riskier(parts):
    s, _, test = parts
    x = test.head(200)[FEATURES]
    low, high = x.assign(loan_percent_income=.15), x.assign(loan_percent_income=.45)
    assert s.pipe.predict_proba(high)[:, 1].mean() > s.pipe.predict_proba(low)[:, 1].mean() + .2
