"""GenAI layer. The model decides; the LLM only explains.

Every text, from the LLM or the built-in template, goes through `check_text`. If an LLM text
fails, the template is used instead, so an unfaithful explanation never reaches a user.
Without ANTHROPIC_API_KEY everything still works, using the template.
"""
import json
import os
import re

from .explain import Decision
from .features import LABELS, ROOT
from .portfolio import TOOL, query_portfolio

MODEL = os.getenv("CREDIT_LLM_MODEL", "claude-haiku-5-5")
PROMPTS = ROOT / "prompts"
BANNED = r"\b(age|aged|old|young|younger|older|elderly|gender|male|female|race|religion|caste|marital|nationality|disab\w+)\b"
# Words that show a factor was mentioned. Used to catch reasons the model did not give.
MENTIONS = {
    "person_home_ownership": r"home ownership|\brent(s|er|ing)?\b|mortgage|own(s)? (a|their) home", "loan_intent": r"loan purpose|purpose of the loan",
    "cb_person_default_on_file": r"(previous|prior|past) default|default on file", "person_income": r"annual income|\bsalary\b|\bearnings\b",
    "person_emp_length": r"years in current employment|employment length|time in (the |their )?job|job tenure", "loan_amnt": r"\bloan amount\b|size of the loan",
    "loan_percent_income": r"share of income|loan-to-income|percent of income", "cb_person_cred_hist_length": r"credit history", "loan_grade": r"\bgrade\b", "loan_int_rate": r"interest rate",
    "emp_missing": r"employment length not given"}


def check_text(text: str, d: Decision) -> list[str]:
    """Return a list of problems. Empty means the text is safe to show."""
    issues, low = [], text.lower()
    used = {f.feature for f in d.factors}
    # the requested amount is always allowed: it is a fact of the application, not a reason
    for feat, pat in MENTIONS.items():
        if feat not in used and feat != "loan_amnt" and re.search(pat, low):
            if feat == "emp_missing" or (feat == "person_emp_length" and "emp_missing" in used):
                continue
            issues.append(f"unsupported factor: {LABELS[feat]}")
    if m := re.search(BANNED, low):
        issues.append(f"protected attribute: {m.group(0)}")
    allowed = {d.pd_pct, float(d.loan_amount), round(d.pd_pct)} | {float(x.replace(",", "")) for f in d.factors for x in re.findall(r"\d[\d,]*\.?\d*", f.value)}
    body = re.sub(r"(?m)^\s*\d+\.\s", "", text)  # list numbering is not a claim
    for n in re.findall(r"\d[\d,]*\.?\d*", body):
        if float(n.replace(",", "").rstrip(".")) not in allowed:
            issues.append(f"unsupported number: {n}")
    if f"{d.pd_pct}%" not in text:
        issues.append("probability of default missing or changed")
    others = {"approve", "review", "decline"} - {d.band}
    if any(re.search(rf"(decision|recommendation|outcome):?\W*{o}", low) for o in others):
        issues.append("decision changed")
    return issues


def template_explanation(d: Decision) -> str:
    up = [f for f in d.factors if f.direction == "raises"]
    down = [f for f in d.factors if f.direction == "lowers"]
    say = lambda f: f"{f.label} ({f.value})"
    out = [f"Decision: {d.band}. The model puts the probability of default at {d.pd_pct}%."]
    if up:
        out += ["", "What raises the risk:"] + [f"- {say(f).capitalize()}" for f in up]
    if down:
        out += ["", "What lowers the risk:"] + [f"- {say(f).capitalize()}" for f in down]
    return "\n".join(out)


def template_memo(d: Decision) -> str:
    risks = [f for f in d.factors if f.direction == "raises"]
    mitig = [f for f in d.factors if f.direction == "lowers"]
    lines = lambda fs: "\n".join(f"- {f.label.capitalize()}: {f.value}" for f in fs) or "- None among the main factors"
    step = {"approve": "Proceed with standard document checks.", "review": "Refer to an underwriter. The model alone should not decide this case.",
            "decline": "Decline, and send the applicant the main reasons above."}[d.band]
    return (f"# Credit memo\n\n**Requested amount:** {d.loan_amount:,}\n\n**Probability of default:** {d.pd_pct}%\n\n**Decision: {d.band}**\n\n"
            f"## Key risks\n{lines(risks)}\n\n## Mitigants\n{lines(mitig)}\n\n## Next step\n{step}\n")


def _client():
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return anthropic.Anthropic()


def _write(kind: str, d: Decision, fallback, client=None) -> dict:
    client = client or _client()
    if client is None:
        return {"text": fallback(d), "source": "template", "issues": []}
    system = (PROMPTS / f"{kind}_v1.md").read_text()
    try:
        r = client.messages.create(model=MODEL, max_tokens=700, system=system, messages=[{"role": "user", "content": d.to_prompt()}])
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        issues = check_text(text, d)
    except Exception as e:  # network or API problem: the app must still answer
        return {"text": fallback(d), "source": "template", "issues": [f"LLM call failed: {type(e).__name__}"]}
    if issues:
        return {"text": fallback(d), "source": "template", "issues": issues}
    return {"text": text, "source": MODEL, "issues": []}


def explain(d: Decision, client=None) -> dict:
    return _write("explanation", d, template_explanation, client)


def memo(d: Decision, client=None) -> dict:
    return _write("memo", d, template_memo, client)


def ask_portfolio(question: str, df, client=None) -> dict:
    """Answer a plain-English question. The LLM picks filters; pandas computes the numbers."""
    client = client or _client()
    if client is None:
        return {"text": "Set ANTHROPIC_API_KEY to ask questions in plain English, or use the filters.", "results": []}
    system, msgs, results = (PROMPTS / "portfolio_v1.md").read_text(), [{"role": "user", "content": question}], []
    for _ in range(5):
        r = client.messages.create(model=MODEL, max_tokens=700, system=system, tools=[TOOL], messages=msgs)
        if r.stop_reason != "tool_use":
            return {"text": "".join(b.text for b in r.content if b.type == "text"), "results": results}
        msgs.append({"role": "assistant", "content": r.content})
        out = []
        for b in r.content:
            if b.type == "tool_use":
                try:
                    res = query_portfolio(df, **b.input)
                except (ValueError, TypeError) as e:
                    res = {"error": str(e)}
                results.append({"filters": b.input, "result": res})
                out.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(res)})
        msgs.append({"role": "user", "content": out})
    return {"text": "I could not answer that with the data available.", "results": results}
