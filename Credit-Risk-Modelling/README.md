# Credit Risk Modelling with Explainable AI

A model that estimates the chance of a loan defaulting, explains each decision, and writes the explanation in plain language with safety checks.

**Tools:** Python (scikit-learn, SHAP, Streamlit, Plotly), Claude API (optional)  **Data:** [Credit Risk Dataset (Kaggle, laotse)](https://www.kaggle.com/datasets/laotse/credit-risk-dataset), 32,581 loans  **Brief:** [13_Credit_Risk_Modelling](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/13_Credit_Risk_Modelling)

![Demo](docs/demo.gif)

## Main results

1. **The final model reaches a test AUC of 0.90** without using the lender's grade, the interest rate or the applicant's age.
2. **A higher score was available but misleading.** Adding grade and rate gives 0.95, but those are the lender's own opinion and would not exist before manual grading.
3. **Affordability matters most.** Default jumps from 22% to 69% once a loan passes 30% of income.
4. **The usual 0.50 cut-off is too lenient.** If a missed default costs five times as much as a lost good customer, the best cut-off is 0.16, which lowers the cost by 31%.
5. **Dropping age costs almost nothing** (AUC 0.904 to 0.901).

## Models compared

| Features | Model | Test AUC | PR-AUC | KS |
|---|---|---|---|---|
| All features | Logistic regression | 0.872 | 0.705 | 0.61 |
| All features | Gradient boosting | 0.949 | 0.908 | 0.76 |
| No grade or rate | Gradient boosting | 0.904 | 0.820 | 0.64 |
| No grade, rate or age | Logistic regression | 0.808 | 0.616 | 0.47 |
| **No grade, rate or age, tuned** | **Gradient boosting (used)** | **0.901** | **0.814** | **0.63** |

## Decisions

| Band | Probability of default | Applicants | Actually defaulted (test set) |
|---|---|---|---|
| Approve | under 16% | 65% | 6% |
| Review by a person | 16% to 50% | 22% | 28% |
| Decline | 50% or more | 13% | 92% |

![Threshold](charts/03_threshold.png)

## Model tests

| Test | Result | Target | |
|---|---|---|---|
| 5-fold AUC | 0.894 ± 0.004 | std under 0.01 | Pass |
| Overfitting (train minus test AUC) | 0.022 | under 0.03 | Pass |
| Calibration error by decile | 1.3 points | under 3 | Pass |
| Stability (PSI) | 0.003 | under 0.1 | Pass |
| Fairness: approval of good customers by age | 76.9% to 80.0% | documented | Gap 3.1 points |

## How the GenAI layer stays safe

**The model decides. The language model only explains.** It receives the score, the band and the five main SHAP factors, and nothing else. Every text is then checked before it is shown:

- It may mention only the factors that SHAP gave.
- Every number must match the model's output.
- Age, gender and other protected attributes are blocked.
- The decision must not change.

A text that fails is replaced by a fixed template. Portfolio questions go through one query tool with fixed filters, so the LLM never writes code or invents a number.

**What was tested:** 37 automated tests pass, covering 100 applicants, 20 portfolio questions checked against separate pandas code, and deliberately wrong LLM texts. **What was not:** no live LLM calls were made, so the quality of real LLM text has not been measured. Without an API key, the app uses the template.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py        # the app
python -m pytest tests      # the tests
```

For LLM text, set `ANTHROPIC_API_KEY` in your environment. To change the model, set `CREDIT_LLM_MODEL`.

## Files

| File | What it holds |
|---|---|
| [`credit_risk_model.ipynb`](credit_risk_model.ipynb) | Cleaning, EDA, models, threshold, tests, SHAP |
| [`app.py`](app.py) | Streamlit app: applicant form, score, reasons, credit memo, portfolio |
| [`credit_risk/`](credit_risk/) | Shared code: features, explanations, GenAI layer, portfolio tool |
| [`prompts/`](prompts/) | Versioned prompts |
| [`tests/`](tests/) | Model and guardrail tests |
| `model/`, `data/`, `charts/`, `outputs/` | Saved model, data, charts and result tables |

## Limitations

- **For learning only,** not for real lending decisions.
- The data has no dates, so the model was not tested on later loans.
- The 5-to-1 cost ratio is an assumption. At 2-to-1 the best cut-off would be 0.31, and at 10-to-1 it would be 0.10.
- Refused applicants are not in the data, so the model knows only people who got a loan.
- Length of credit history is still related to age, so fairness needs regular checks.
