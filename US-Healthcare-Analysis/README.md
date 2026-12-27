# US Healthcare Analysis: from data cleaning to advanced analytics

**Tools:** Excel and Python  **Dataset:** [Healthcare Dataset (Kaggle, prasad22)](https://www.kaggle.com/datasets/prasad22/healthcare-dataset), 55,500 hospital admissions, May 2019 to May 2024

> **Main finding:** no condition, insurer or admission type costs meaningfully more than another. The dataset is synthetic (randomly generated), so "no real difference" is the correct answer.

---

## 1. Key results

| Measure | Brief's method | Copied rows also removed |
|---|---|---|
| Admissions | 54,966 | 50,000 |
| Total billed | $1.40 billion | $1.28 billion |
| Average bill | $25,595 | $25,606 |
| Average stay | 15.5 days | 15.5 days |
| Beds occupied on average | 466 | 424 |
| Bill by condition, p-value | 0.047 | 0.150 |

**The brief misses 4,966 copied rows.** The project brief removes 534 exact duplicates. Another 4,966 rows match an existing admission on 14 of 15 columns, and only the age differs (by 1 to 5 years). I kept the brief's 54,966 rows as the main basis so its check values still match, flagged the copies in `Is_Near_Duplicate`, and tested both versions. The copies cause two false results:

- They create the only "significant" test in the project (bill by condition).
- They make a prediction model look 43% accurate when it is really 34%, about the same as guessing.

---

## 2. What is in this folder

| File | What it is |
|---|---|
| `Healthcare_Analysis.xlsx` | The workbook: Raw → Clean → Cleaning_Log → Pivots → Tests → Advanced → Insights |
| `data/healthcare_dataset.csv` | Original data, unchanged |
| `data/healthcare_clean.csv` | Cleaned data with the new columns |
| `scripts/01_data_cleaning.py` | Cleans the data |
| `scripts/02_analysis.py` | Statistics, models and charts |
| `scripts/03_build_excel.py` | Builds the workbook |
| `charts/` | Charts as PNG images |
| `output/` | Cleaning log and all results as files |

---

## 3. Data cleaning

| # | Step | Result |
|---|---|---|
| 1 | Set data types (dates, decimals) | 55,500 rows × 15 columns |
| 2 | Check missing values | 0 blanks |
| 3 | Remove exact duplicates | 534 removed → 54,966 rows |
| 4 | Flag near-duplicates (only age differs) | 4,966 flagged → 50,000 unique admissions |
| 5 | Fix name casing (`DAvId muNoZ` → `David Munoz`) | 54,933 names |
| 6 | Tidy hospital names (stray commas, dangling "and") | 14,394 names |
| 7 | Round bills to 2 decimals | Done |
| 8 | Flag negative bills as refunds | 108 in the raw data, 106 after step 3. Left out of revenue and averages |
| 9 | Check discharge is not before admission | 0 errors |
| 10 | Calculate length of stay | 1 to 30 days, mean 15.5 |
| 11 | Add age groups and bill bands | 6 age groups, 4 bill bands plus refunds |
| 12 | Add year, quarter, month | 2019 and 2024 are partial years |
| 13 | Check category values | All valid |

---

## 4. Analysis, from basic to advanced

### Level 1: Basic (what does the data look like?)

Age, bill and length of stay are spread evenly. Real hospital data would bunch up, with many short stays and a few very expensive ones.

![Distributions](charts/01_distributions.png)

### Level 2: Intermediate (do groups differ?)

| Grouped by | Lowest average bill | Highest average bill |
|---|---|---|
| Condition | $25,206 (Cancer) | $25,859 (Obesity) |
| Insurer | $25,459 (UnitedHealthcare) | $25,678 (Medicare) |
| Admission type | $25,551 (Emergency) | $25,663 (Elective) |

![Average bill](charts/02_average_bill.png)

- Each insurer brings in about 20% of revenue.
- The under-18 group averages $28,513, but it has only 116 patients and every one is a copied row, so ignore it.
- Admissions run at about 11,000 a year. The daily rate slipped about 3% over almost five years, which is too small to matter for planning.

![Monthly trend](charts/03_monthly_trend.png)
![Test results](charts/04_test_results.png)

### Level 3: Statistical tests (are the differences real?)

| Question | Test | Result | Answer |
|---|---|---|---|
| Is the bill the same for all conditions? | ANOVA | p = 0.047, or 0.150 without the copies | No real difference |
| Are test results related to condition? | Chi-square | p = 0.209 | No |
| Do emergency patients stay longer than elective? | Welch t-test | 15.58 vs 15.51 days, p = 0.42 | No |
| Do older patients cost more? | Correlation | r = −0.003 | No |
| Do longer stays cost more? | Correlation | r = −0.005 | No |
| Is there a season? | Chi-square, adjusted for days in month | p = 0.12 | No clear season |

I ran 27 group and correlation tests in total. With that many, one false alarm at p < 0.05 is expected. After correcting for this (Benjamini-Hochberg method), **none is significant**. Condition explains only 0.02% of the variation in bills.

![P-values](charts/06_pvalues.png)

### Level 4: Advanced (can we predict or segment?)

| Method | Question | Result |
|---|---|---|
| Multiple regression | What explains the bill? | R² = 0.04%. Nothing does |
| Random forest, logistic regression | Can we predict the test result? | 34% and 33% when tested fairly, against 33% for guessing |
| K-means clustering | Are there natural patient groups? | No. The clusters are no better than random noise |
| Forecasting (4 methods) | How many admissions next year? | About 840 to 930 a month. Average error is 2% to 3% |

**Watch for data leakage.** With an ordinary random split, the random forest scores 43%. It is right on 100% of the rows whose copy it saw in training, and on only 34% of the rest. Keeping each record and its copy on the same side of the split removes the false gain.

![Model leakage](charts/05_model_leakage.png)
![Forecast](charts/07_forecast.png)

---

## 5. Checks

- All 13 data checks on the `Tests` sheet pass, and the workbook has no formula errors.
- Totals, averages and test results in Excel match the Python results.

---

## 6. Recommendations

1. **Stop duplicates at the source.** Match on patient, admission date and hospital, and ignore age.
2. **Block negative bills** unless they are coded as refunds.
3. **Make no pricing or insurer decisions from this data.**
4. **Collect fields that would explain cost:** diagnosis and procedure codes, actual cost, amount paid, readmission flag and real hospital IDs.
5. **Reuse the workbook with real data.** The checks and tests will still apply.

---

## 7. How to use it

**Excel:** open `Healthcare_Analysis.xlsx`. It opens on `Insights`; the other sheets show the working behind each result.

**Python:** from this folder, run:

```bash
pip install -r requirements.txt
python scripts/01_data_cleaning.py
python scripts/02_analysis.py
python scripts/03_build_excel.py
```

## 8. Limitations

- The data is synthetic, so nothing here describes real hospitals or patients.
- The `Pivots` sheet uses live formulas. It has no native Excel PivotTables.
- The models on the `Advanced` sheet were run in Python, so those results do not update if the Excel data changes.
- "Billed" is not the same as paid, and it is not the cost of care.
