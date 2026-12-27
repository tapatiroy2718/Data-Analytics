"""Credit decision assistant. Run with: streamlit run app.py"""
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from credit_risk.explain import Scorer
from credit_risk.features import load
from credit_risk.genai import MODEL, ask_portfolio, explain, memo
from credit_risk.portfolio import query_portfolio

st.set_page_config(page_title="Credit decision assistant", layout="wide")
scorer = st.cache_resource(Scorer)()
data = st.cache_data(load)()
live = bool(os.getenv("ANTHROPIC_API_KEY"))

st.title("Credit decision assistant")
st.caption("The model decides and the text explains. Demo on public data: not for real lending decisions. "
           + (f"Explanations by {MODEL}, checked before display." if live else "Explanations use the built-in template. Set ANTHROPIC_API_KEY for LLM text."))
applicant, portfolio = st.tabs(["One applicant", "Portfolio"])

with applicant:
    form, result = st.columns([1, 1.7], gap="large")
    with form, st.form("applicant"):
        income = st.number_input("Annual income", 4000, 6_000_000, 45_000, 1000)
        amount = st.number_input("Loan amount", 500, 35_000, 15_000, 500)
        purpose = st.selectbox("Loan purpose", ["DEBTCONSOLIDATION", "EDUCATION", "HOMEIMPROVEMENT", "MEDICAL", "PERSONAL", "VENTURE"],
                               format_func=lambda v: {"DEBTCONSOLIDATION": "Debt consolidation", "HOMEIMPROVEMENT": "Home improvement"}.get(v, v.title()))
        home = st.selectbox("Home ownership", ["RENT", "MORTGAGE", "OWN", "OTHER"], format_func=str.title)
        known = st.checkbox("Employment length is known", True)
        job = st.number_input("Years in current employment", 0, 60, 4)
        history = st.number_input("Length of credit history (years)", 2, 30, 5)
        prior = st.radio("Previous default on file", ["N", "Y"], format_func={"N": "No", "Y": "Yes"}.get, horizontal=True)
        st.form_submit_button("Assess", type="primary", width="stretch")
    row = pd.Series({"person_income": income, "loan_amnt": amount, "loan_intent": purpose, "person_home_ownership": home, "person_emp_length": float(job) if known else float("nan"),
                     "emp_missing": int(not known), "cb_person_cred_hist_length": history, "cb_person_default_on_file": prior, "loan_percent_income": round(amount / income, 2)})
    d = scorer.decide(row)
    with result:
        a, b, c = st.columns(3)
        a.metric("Decision", d.band.title())
        b.metric("Probability of default", f"{d.pd_pct}%")
        c.metric("Loan as a share of income", f"{amount / income:.0%}")
        if amount / income > .83:
            st.warning("This loan share is outside the range the model was trained on, so the score is less reliable.")
        fs = d.factors[::-1]
        f = go.Figure(go.Bar(x=[x.impact for x in fs], y=[f"{x.label}: {x.value}" for x in fs], orientation="h", marker_color=["#f47230" if x.impact > 0 else "#257de0" for x in fs]))
        f.update_layout(title="Main reasons (orange raises risk, blue lowers it)", height=300, margin=dict(l=0, r=0, t=40, b=0), xaxis_title="Effect on the score")
        st.plotly_chart(f, width="stretch")
        e = explain(d)
        st.subheader("Explanation")
        st.markdown(e["text"])
        if e["issues"]:
            st.info("The LLM text failed a check, so the template is shown: " + "; ".join(e["issues"]))
        st.download_button("Download credit memo", memo(d)["text"], "credit_memo.md")

with portfolio:
    if live:
        q = st.text_input("Ask about the portfolio", placeholder="Default rate for renters with debt-consolidation loans?")
        if q:
            ans = ask_portfolio(q, data)
            st.markdown(ans["text"])
            with st.expander("Numbers behind the answer"):
                st.json(ans["results"])
    else:
        st.info("Plain-English questions need ANTHROPIC_API_KEY. The filters below use the same query tool.")
    x = st.columns(4)
    pick = lambda col, label, opts: (lambda v: None if v == "Any" else v)(col.selectbox(label, ["Any"] + opts))
    flt = {"home_ownership": pick(x[0], "Home ownership ", ["RENT", "MORTGAGE", "OWN", "OTHER"]), "purpose": pick(x[1], "Purpose", sorted(data.loan_intent.unique())),
           "grade": pick(x[2], "Grade", list("ABCDEFG")), "previous_default": pick(x[3], "Previous default", ["Y", "N"])}
    lo, hi = st.slider("Loan as a share of income (%)", 0, 100, (0, 100))
    r = query_portfolio(data, **flt, min_loan_to_income=lo / 100, max_loan_to_income=hi / 100)
    if r["loans"]:
        y = st.columns(4)
        y[0].metric("Loans", f"{r['loans']:,}")
        y[1].metric("Default rate", f"{r['default_rate_pct']}%")
        y[2].metric("Average loan", f"{r['average_loan']:,}")
        y[3].metric("Median income", f"{r['median_income']:,}")
        if r["loans"] < 100:
            st.warning("Fewer than 100 loans, so this rate is uncertain.")
    else:
        st.write("No loans match these filters.")
