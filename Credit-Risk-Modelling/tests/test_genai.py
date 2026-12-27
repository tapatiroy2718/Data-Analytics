"""Guardrail tests. They use a fake LLM, so they need no API key and cost nothing."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from credit_risk.explain import Scorer
from credit_risk.features import load
from credit_risk.genai import ask_portfolio, check_text, explain, memo, template_explanation, template_memo
from credit_risk.portfolio import query_portfolio


class FakeLLM:
    """Returns the given replies in order."""
    def __init__(self, *replies):
        self.replies, self.calls, self.messages = list(replies), [], self

    def create(self, **kw):
        self.calls.append(kw)
        r = self.replies.pop(0)
        return NS(stop_reason="end_turn", content=[NS(type="text", text=r)]) if isinstance(r, str) else r


@pytest.fixture(scope="module")
def data():
    return load()


@pytest.fixture(scope="module")
def decisions(data):
    s = Scorer()
    return [s.decide(r) for _, r in data.sample(100, random_state=7).iterrows()]


def test_template_is_faithful_for_100_applicants(decisions):
    assert [i for d in decisions for i in check_text(template_explanation(d), d) + check_text(template_memo(d), d)] == []


def test_guard_catches_age(decisions):
    d = decisions[0]
    assert any("protected" in i for i in check_text(template_explanation(d) + "\nThe applicant is young.", d))


def test_guard_catches_changed_probability(decisions):
    d = decisions[0]
    assert check_text(template_explanation(d).replace(f"{d.pd_pct}%", "3.3%"), d)


def test_guard_catches_invented_factor(decisions):
    for d in decisions[:20]:
        assert any("unsupported factor" in i for i in check_text(template_explanation(d) + "\nThe interest rate is a concern.", d))


def test_guard_catches_changed_decision(decisions):
    d = next(x for x in decisions if x.band == "decline")
    assert any("decision" in i for i in check_text(template_explanation(d).replace("Decision: decline", "Decision: approve"), d))


def test_good_llm_text_is_used(decisions):
    d = decisions[0]
    out = explain(d, FakeLLM(template_explanation(d)))
    assert out["source"] != "template" and out["issues"] == []


def test_bad_llm_text_is_replaced(decisions):
    d = decisions[0]
    out = explain(d, FakeLLM("You were declined because of your age."))
    assert out["source"] == "template" and out["issues"] and out["text"] == template_explanation(d)


def test_llm_error_falls_back(decisions):
    assert memo(decisions[0], FakeLLM())["source"] == "template"


def test_llm_never_receives_age_or_grade(decisions):
    llm = FakeLLM("x")
    explain(decisions[0], llm)
    sent = llm.calls[0]["messages"][0]["content"]
    assert "person_age" not in sent and "grade" not in sent and '"age"' not in sent


# 20 portfolio questions, each checked against a separate hand-written filter
Q = [({}, lambda d: d.loan_amnt > 0), ({"home_ownership": "RENT"}, lambda d: d.person_home_ownership == "RENT"), ({"home_ownership": "OWN"}, lambda d: d.person_home_ownership == "OWN"),
     ({"home_ownership": "RENT", "purpose": "DEBTCONSOLIDATION"}, lambda d: (d.person_home_ownership == "RENT") & (d.loan_intent == "DEBTCONSOLIDATION")),
     ({"purpose": "MEDICAL"}, lambda d: d.loan_intent == "MEDICAL"), ({"purpose": "VENTURE"}, lambda d: d.loan_intent == "VENTURE"), ({"grade": "A"}, lambda d: d.loan_grade == "A"), ({"grade": "G"}, lambda d: d.loan_grade == "G"),
     ({"previous_default": "Y"}, lambda d: d.cb_person_default_on_file == "Y"), ({"previous_default": "N"}, lambda d: d.cb_person_default_on_file == "N"), ({"min_income": 100000}, lambda d: d.person_income >= 100000),
     ({"max_income": 35000}, lambda d: d.person_income <= 35000), ({"min_loan_to_income": .3}, lambda d: d.loan_percent_income >= .3), ({"max_loan_to_income": .1}, lambda d: d.loan_percent_income <= .1),
     ({"min_loan_amount": 20000}, lambda d: d.loan_amnt >= 20000), ({"max_loan_amount": 5000}, lambda d: d.loan_amnt <= 5000), ({"min_interest_rate": 15}, lambda d: d.loan_int_rate >= 15),
     ({"min_income": 50000, "max_income": 80000}, lambda d: d.person_income.between(50000, 80000)), ({"grade": "D", "home_ownership": "RENT"}, lambda d: (d.loan_grade == "D") & (d.person_home_ownership == "RENT")),
     ({"purpose": "EDUCATION", "previous_default": "Y", "min_loan_amount": 10000}, lambda d: (d.loan_intent == "EDUCATION") & (d.cb_person_default_on_file == "Y") & (d.loan_amnt >= 10000))]


@pytest.mark.parametrize("filters,mask", Q, ids=[str(f) for f, _ in Q])
def test_portfolio_answers(data, filters, mask):
    x, r = data[mask(data)], query_portfolio(data, **filters)
    assert r["loans"] == len(x) and r["defaults"] == x.loan_status.sum() and r["default_rate_pct"] == round(x.loan_status.mean() * 100, 1)


def test_unknown_filters_are_refused(data):
    for bad in ({"age": 30}, {"purpose": "CASINO"}, {"min_person_age": 20}):
        with pytest.raises(ValueError):
            query_portfolio(data, **bad)


def test_question_goes_through_the_tool(data):
    call = NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t1", input={"home_ownership": "RENT"})])
    out = ask_portfolio("Default rate for renters?", data, FakeLLM(call, "31.6% of renters defaulted."))
    assert out["results"][0]["result"]["default_rate_pct"] == 31.6 and "31.6" in out["text"]
