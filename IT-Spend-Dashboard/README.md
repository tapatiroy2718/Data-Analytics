# IT Spend Dashboard

A company's IT department looks **$47.5M over plan**. This project shows that it is really **$36.6M under**, and explains why. It comes as a dashboard for Power BI, Tableau Public and Looker Studio, all using the same data model.

**Tools:** Power BI (DAX, Power Query), Tableau Public, Looker Studio, Python (pandas, Matplotlib)  **Data:** [Microsoft IT Spend Analysis sample](https://github.com/microsoft/powerbi-desktop-samples), 166,216 records for 2014  **Brief:** [04_IT_Department_Dashboard](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/04_IT_Department_Dashboard)

![Executive overview](charts/page1_overview.png)

*The page pictures here are previews drawn in Python from the same data model. They are not screenshots of the BI tools.*

## Main results

1. **The plan contains a −$84.0M entry that nobody owns.** It has no spending behind it and looks like an unassigned savings target. Without it, the plan is $895.0M and IT spent $858.4M.
2. **Infrastructure is 3% over plan, not 48%.** Most of the placeholder ($73.0M) sits in its plan. The real overspend is $8.1M.
3. **December is the real problem:** $21.8M (30%) over plan, even without the placeholder.
4. **Overspending is concentrated.** Networking (+$9.2M), Productivity (+$7.7M) and SSO (+$2.5M) make up 64% of it.
5. **Forecasts did not improve during the year.** LE2 looks almost perfect (0.1% off), but 9 of its 12 months were already known. In the months they had to predict, the three estimates missed by 16% to 18%, no better than the original plan (17%).
6. **One internal transfer distorts the VP ranking.** $125.3M left Jim Wheeler's cost centre and landed with three other VPs. It nets to zero, so the VP page removes it.

| Variance ($M) | As reported | On real cost lines |
|---|---|---|
| **Total** | **+47.5 (+5.9%)** | **−36.6 (−4.1%)** |
| Infrastructure | +81.1 (+48.0%) | +8.1 (+3.4%) |
| Functional | −24.5 (−8.4%) | −27.7 (−9.4%) |
| BU Support | −6.5 (−2.5%) | −8.0 (−3.1%) |
| Enablement | −0.8 (−1.8%) | −5.5 (−11.5%) |
| Governance | −1.8 (−3.7%) | −3.6 (−6.9%) |

## Open the dashboard

| Tool | File | How |
|---|---|---|
| **Power BI** | [`powerbi/IT_Spend_Dashboard.pbip`](powerbi/) | Download the repository, open the file in Power BI Desktop and press **Refresh**. It reads the data from this repository. Choose *Anonymous* if asked. Use *Save as* to make a `.pbix` |
| **Tableau Public** | [`tableau/IT_Spend_Dashboard.twbx`](tableau/) | Open in Tableau Public (2026.1 or later). The data is inside the file. Use *Save to Tableau Public* to publish it |
| **Looker Studio** | [`looker_studio/BUILD_GUIDE.md`](looker_studio/BUILD_GUIDE.md) | Looker Studio cannot import a file, so this guide gives the upload, the formulas and each page |

**Pages:** 1 Executive overview, 2 Where the money goes, 3 Accountability, 4 Forecast accuracy.

<details><summary>Show the other three pages</summary>

![Where the money goes](charts/page2_spend.png)
![Accountability](charts/page3_accountability.png)
![Forecast accuracy](charts/page4_forecast.png)

</details>

## Data model

A star schema: one fact table and seven dimensions, joined one-to-many.

```
Date ──────┐
Department ┤
CostElement┤
Country ───┼──< Fact (Value)
BusinessArea
ITArea ────┤
Scenario ──┘   (Actual, Plan, LE1, LE2, LE3)
```

`CostElement[LineType]` marks each cost as *Real cost line*, *Placeholder* or *Internal transfer*, so every tool can filter the two distortions the same way. All 28 DAX measures are in [`powerbi/measures.dax`](powerbi/measures.dax).

## Checks

- Totals match the raw file: Actual $858.4M, Plan $811.0M.
- No orphan keys and no duplicate keys in any dimension.
- Every measure filters one scenario. Adding them together gives a meaningless $4.2B.
- The Power BI report passes Microsoft's report validator and file schemas. The Tableau workbook passes Tableau's official schema.

Results are in [`outputs/validation_tests.csv`](outputs/validation_tests.csv).

## Recommendations

1. **Find the owner of the −$84.0M,** or take it out of the plan, before asking Infrastructure to cut anything.
2. **Investigate December first.** One year of data cannot show whether it happens every year.
3. **Score forecasts only on the months they had to predict.**
4. **Give every cost centre a plan.** Eight VPs spent money without one.
5. **Remove internal transfers** before ranking VPs.

The one-page version is in [CFO_BRIEF.md](CFO_BRIEF.md).

## Run the Python part

```bash
pip install -r requirements.txt
python scripts/01_prepare.py   # cleans the data and builds data_model/
python scripts/02_analyse.py   # tests, results and page previews
```

## Limitations

- This is sample data for one year, so habits such as year-end spending cannot be proven.
- Reading the placeholder as a savings target is an interpretation. The data does not say what it is.
- DAX results were checked against Python by logic, not by running both side by side.

**Data provided by obviEnce (www.obvience.com). obviEnce ©**
