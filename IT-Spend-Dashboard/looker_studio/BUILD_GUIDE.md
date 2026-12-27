# Build it in Looker Studio

Looker Studio has no file to import, so this guide rebuilds the four pages. Both data files are ready.

## 1. Add the data

1. Go to [lookerstudio.google.com](https://lookerstudio.google.com) and choose **Create → Data source → File Upload**.
2. Upload [`data_model/it_spend_flat.csv`](../data_model/it_spend_flat.csv). Set `Date` to *Date* and the five money columns to *Number*, with *Sum*.
3. Upload [`outputs/forecast_accuracy.csv`](../outputs/forecast_accuracy.csv) as a second data source.

## 2. Add these fields

Choose **Add a field** in the first data source.

| Field | Formula | Type |
|---|---|---|
| Actual M | `SUM(Actual) / 1000000` | Number |
| Plan reported M | `SUM(Plan) / 1000000` | Number |
| Variance reported M | `(SUM(Actual) - SUM(Plan)) / 1000000` | Number |
| Variance reported % | `(SUM(Actual) - SUM(Plan)) / SUM(Plan)` | Percent |
| Plan real M | `SUM(CASE WHEN LineType != "Placeholder" THEN Plan ELSE 0 END) / 1000000` | Number |
| Variance real M | `SUM(CASE WHEN LineType != "Placeholder" THEN Actual - Plan ELSE 0 END) / 1000000` | Number |
| Variance real % | `SUM(CASE WHEN LineType != "Placeholder" THEN Actual - Plan ELSE 0 END) / SUM(CASE WHEN LineType != "Placeholder" THEN Plan ELSE 0 END)` | Percent |
| Variance VP M | `SUM(CASE WHEN LineType = "Real cost line" THEN Actual - Plan ELSE 0 END) / 1000000` | Number |
| Transfer M | `SUM(CASE WHEN LineType = "Internal transfer" THEN Actual ELSE 0 END) / 1000000` | Number |
| LE1 real M, LE2 real M, LE3 real M | `SUM(CASE WHEN LineType != "Placeholder" THEN LE1 ELSE 0 END) / 1000000` (then LE2, LE3) | Number |

## 3. Build the pages

Add drop-down controls for `ITArea`, `BusinessArea` and `Region` to every page.

| Page | Charts |
|---|---|
| **Executive overview** | Scorecards: Actual M, Plan reported M, Variance reported M, Plan real M, Variance real M. Time series by `Date` (month): Actual M, Plan real M, Plan reported M. Two bar charts by `ITArea`: Variance reported M and Variance real M |
| **Where the money goes** | Treemap: `CostGroup`, `CostSubGroup`, Actual M (filter out *Placeholder*). Bars: Variance real M by `BusinessArea` and by `Region`. Geo chart: `Country`, Actual M |
| **Accountability** | Table by `VP`: Actual M, Plan real M, Transfer M, Variance VP M. Bars: Variance VP M by `VP` (top 10) and Variance real M by `ITSubArea` (top 10) |
| **Forecast accuracy** | Time series: Actual M, LE1 real M, LE2 real M, LE3 real M. Table from the second data source |

## 4. Check it

| Scorecard | Should show |
|---|---|
| Actual M | 858.4 |
| Plan reported M | 811.0 |
| Plan real M | 895.0 |
| Variance reported M | 47.5 |
| Variance real M | −36.6 |

Add this line to every page: *Data provided by obviEnce (www.obvience.com). obviEnce ©*
