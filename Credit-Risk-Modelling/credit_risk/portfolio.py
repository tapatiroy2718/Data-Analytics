"""One safe query tool over the loan portfolio. No free-form code or SQL from the LLM."""
CATS = {"home_ownership": "person_home_ownership", "purpose": "loan_intent", "grade": "loan_grade", "previous_default": "cb_person_default_on_file"}
NUMS = {"income": "person_income", "loan_amount": "loan_amnt", "loan_to_income": "loan_percent_income", "interest_rate": "loan_int_rate"}

TOOL = {
    "name": "query_portfolio",
    "description": "Filter the loan portfolio and return the number of loans, default rate and averages. All filters are optional and combine with AND.",
    "input_schema": {"type": "object", "additionalProperties": False, "properties": {
        "home_ownership": {"type": "string", "enum": ["RENT", "MORTGAGE", "OWN", "OTHER"]},
        "purpose": {"type": "string", "enum": ["EDUCATION", "MEDICAL", "VENTURE", "PERSONAL", "DEBTCONSOLIDATION", "HOMEIMPROVEMENT"]},
        "grade": {"type": "string", "enum": list("ABCDEFG")}, "previous_default": {"type": "string", "enum": ["Y", "N"]},
        **{f"{side}_{k}": {"type": "number", "description": ("Share between 0 and 1" if k == "loan_to_income" else "")} for k in NUMS for side in ("min", "max")}}}}


def query_portfolio(df, **filters) -> dict:
    d = df
    for k, v in filters.items():
        if v is None:
            continue
        side, _, name = k.partition("_")
        if k in CATS:
            if v not in set(df[CATS[k]]):
                raise ValueError(f"unknown value for {k}: {v}")
            d = d[d[CATS[k]] == v]
        elif side in ("min", "max") and name in NUMS:
            d = d[d[NUMS[name]] >= v] if side == "min" else d[d[NUMS[name]] <= v]
        else:
            raise ValueError(f"unknown filter: {k}")
    n = len(d)
    if n == 0:
        return {"loans": 0}
    return {"loans": n, "defaults": int(d.loan_status.sum()), "default_rate_pct": round(float(d.loan_status.mean() * 100), 1),
            "average_loan": round(float(d.loan_amnt.mean())), "median_income": round(float(d.person_income.median())), "share_of_portfolio_pct": round(n / len(df) * 100, 1)}
