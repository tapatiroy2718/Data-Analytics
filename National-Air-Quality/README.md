# National Air Quality Analysis (India, 2015 to July 2020)

Air pollution in 26 Indian cities, analysed from 29,531 daily city records and more than 3 million hourly readings from the Central Pollution Control Board (CPCB). The project covers data cleaning, pivot tables, dashboards, statistical tests and next-day AQI forecasting.

**Tools:** Excel, Python (pandas, SciPy, statsmodels, scikit-learn, Matplotlib), Claude Sheets

The project follows the guide and task list in [01_National_Air_Quality](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/01_National_Air_Quality).

## Dashboard

![National Air Quality Dashboard](figures/india_dashboard.png)

The dashboard has filters for city, year and season. This picture shows all cities from 2015 to July 2020, with AQI capped at 500 and Ahmedabad corrected. A second dashboard is inside the Excel workbook:

<details><summary>Show the Excel dashboard</summary>

![Excel dashboard](figures/excel_dashboard.png)

</details>

## Main results

1. **Delhi has the worst air (average AQI 297 in 2015-16, capped at 500), then Patna 270, Gurugram 224 and Lucknow 223.** The same four lead over 2015 to July 2020, at 258, 240, 224 and 217.
2. **Ahmedabad's very high AQI is a data fault.** Its CO column is an exact copy of its NO column on 1,317 of 1,400 days. Without that CO, its 2015-16 AQI is about 148, not 311.
3. **Winter is the problem season.** Winter AQI is 1.8 times monsoon AQI in 2015-16.
4. **PM10 and PM2.5 drive the AQI.** One of them sets the AQI on 83% of days.
5. **PM2.5 fell during lockdown, but by less than the simple comparison suggests.** The extra fall is about 23%, not 44%, because 2020 was already cleaner before 25 March.
6. **Next-day AQI can be forecast.** The average error on 2019, which the model never saw, is 18.5 AQI points, against 23.4 for "same as today".

![City ranking](figures/02_city_ranking.png)

## Files

| Main files | What it holds |
|---|---|
| [`AirQuality_Analysis.xlsx`](AirQuality_Analysis.xlsx) | Excel workbook: Raw, Clean, Assumptions, Pivots, Tests, Advanced, Dashboard, Insights |
| [`AirQuality_Summary.pdf`](AirQuality_Summary.pdf) | One-page summary |
| [`README.md`](README.md) | This page |

| Code | What it does |
|---|---|
| [`code/01_clean.py`](code/01_clean.py) | Cleans the raw data |
| [`code/02_analyse.py`](code/02_analyse.py) | Runs the analysis, basic to advanced |
| [`code/03_figures.py`](code/03_figures.py) | Draws the charts |
| [`code/04_build_workbook.py`](code/04_build_workbook.py) | Builds the Excel workbook |

| Raw data | What it holds |
|---|---|
| [`data/city_day.csv`](data/city_day.csv) | Daily data by city |
| [`data/station_day.csv`](data/station_day.csv) | Daily data by station |
| [`data/stations.csv`](data/stations.csv) | Station names, cities and states |

| Cleaned data | What it holds |
|---|---|
| [`data_clean/city_day_clean.csv`](data_clean/city_day_clean.csv) | Cleaned daily data by city |
| [`data_clean/station_day_clean.csv`](data_clean/station_day_clean.csv) | Cleaned daily data by station |
| [`data_clean/stations_clean.csv`](data_clean/stations_clean.csv) | Cleaned station list |
| [`data_clean/cleaning_log.csv`](data_clean/cleaning_log.csv) | What each cleaning rule found |

<details><summary>Figures (11 files)</summary>

| File | What it shows |
|---|---|
| [`figures/01_data_coverage.png`](figures/01_data_coverage.png) | Data coverage by city |
| [`figures/02_city_ranking.png`](figures/02_city_ranking.png) | City ranking |
| [`figures/03_city_month_heatmap.png`](figures/03_city_month_heatmap.png) | City by month heat map |
| [`figures/04_pm_vs_aqi.png`](figures/04_pm_vs_aqi.png) | PM2.5 and PM10 against AQI |
| [`figures/05_delhi_smog_2016.png`](figures/05_delhi_smog_2016.png) | Delhi smog and Diwali night, 2016 |
| [`figures/06_delhi_hour_of_day.png`](figures/06_delhi_hour_of_day.png) | Delhi PM2.5 by hour |
| [`figures/07_six_year_trend.png`](figures/07_six_year_trend.png) | Six-year trend |
| [`figures/08_lockdown.png`](figures/08_lockdown.png) | 2020 lockdown |
| [`figures/09_forecast_delhi_2019.png`](figures/09_forecast_delhi_2019.png) | Next-day forecast, Delhi 2019 |
| [`figures/india_dashboard.png`](figures/india_dashboard.png) | India dashboard |
| [`figures/excel_dashboard.png`](figures/excel_dashboard.png) | Excel dashboard |

</details>

<details><summary>Result tables (31 files, L1 basic to L8 advanced)</summary>

| File | What it holds |
|---|---|
| [`tables/L1_bucket_days_2015_16.csv`](tables/L1_bucket_days_2015_16.csv) | Days in each AQI band |
| [`tables/L1_coverage_by_city_2015_16.csv`](tables/L1_coverage_by_city_2015_16.csv) | Share of days with data |
| [`tables/L1_describe_2015_16.csv`](tables/L1_describe_2015_16.csv) | Basic statistics |
| [`tables/L2_city_2015_16.csv`](tables/L2_city_2015_16.csv) | City summary, 2015-16 |
| [`tables/L2_city_2015_20.csv`](tables/L2_city_2015_20.csv) | City summary, 2015-20 |
| [`tables/L2_city_month_2015_16.csv`](tables/L2_city_month_2015_16.csv) | City by month, 2015-16 |
| [`tables/L2_city_month_2015_20.csv`](tables/L2_city_month_2015_20.csv) | City by month, 2015-20 |
| [`tables/L2_city_year_2015_16.csv`](tables/L2_city_year_2015_16.csv) | City by year, 2015-16 |
| [`tables/L2_city_year_2015_20.csv`](tables/L2_city_year_2015_20.csv) | City by year, 2015-20 |
| [`tables/L2_month.csv`](tables/L2_month.csv) | Average by month |
| [`tables/L2_season.csv`](tables/L2_season.csv) | Average by season |
| [`tables/L2_state_2015_16.csv`](tables/L2_state_2015_16.csv) | Average by state |
| [`tables/L2_station_2015_16.csv`](tables/L2_station_2015_16.csv) | Average by station |
| [`tables/L3_city_year_same_months.csv`](tables/L3_city_year_same_months.csv) | 2015 vs 2016, same months only |
| [`tables/L3_corr_matrix_2015_16.csv`](tables/L3_corr_matrix_2015_16.csv) | Correlation matrix |
| [`tables/L3_correlation.csv`](tables/L3_correlation.csv) | Correlation with AQI |
| [`tables/L3_tests.csv`](tables/L3_tests.csv) | Statistical tests |
| [`tables/L4_delhi_hour.csv`](tables/L4_delhi_hour.csv) | Delhi by hour |
| [`tables/L4_delhi_smog.csv`](tables/L4_delhi_smog.csv) | Delhi smog, November |
| [`tables/L4_diwali_night.csv`](tables/L4_diwali_night.csv) | Diwali night 2016 |
| [`tables/L4_hourly_by_city.csv`](tables/L4_hourly_by_city.csv) | Hour of day, all cities |
| [`tables/L4_lockdown_all.csv`](tables/L4_lockdown_all.csv) | Lockdown, all rows |
| [`tables/L4_lockdown_city.csv`](tables/L4_lockdown_city.csv) | Lockdown by city |
| [`tables/L5_fixed_effects.csv`](tables/L5_fixed_effects.csv) | Same-city, same-month trend |
| [`tables/L5_mann_kendall.csv`](tables/L5_mann_kendall.csv) | Trend test by city |
| [`tables/L5_year_trend.csv`](tables/L5_year_trend.csv) | Yearly averages |
| [`tables/L6_dominant_pollutant.csv`](tables/L6_dominant_pollutant.csv) | Pollutant that sets the AQI |
| [`tables/L7_clusters.csv`](tables/L7_clusters.csv) | City groups |
| [`tables/L8_delhi_2019_predictions.csv`](tables/L8_delhi_2019_predictions.csv) | Delhi forecast, day by day |
| [`tables/L8_forecast.csv`](tables/L8_forecast.csv) | Forecast accuracy |
| [`tables/extra_results.json`](tables/extra_results.json) | Other single results |

</details>

## Data used

| File | Rows | Used for |
|---|---|---|
| `city_day.csv` | 29,531 | Main file, 26 cities |
| `station_day.csv` | 108,035 | State and station averages, 110 stations |
| `stations.csv` | 230 | Station names, cities and states |
| `city_hour.csv` | 707,875 | Delhi by hour, Diwali night |
| `station_hour.csv` | 2,589,083 | Hour-of-day pattern for every city (Python only, too big for Excel) |

`city_hour.csv` (66 MB) and `station_hour.csv` (220 MB) are not in this repo because of their size. Download them from the [Kaggle dataset](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india).

**Part A** means 2015-2016 with 10 cities. **Part B** means 2015 to 1 July 2020 with 26 cities.

---

## Step 1: Data cleaning

Raw files were not changed. Counts below are for `city_day.csv`; the station counts are in `data_clean/cleaning_log.csv`.

| Rule | Check | Found | What I did |
|---|---|---|---|
| C1 | Dates stored as text | 0 bad dates | Converted to real dates |
| C2 | Duplicate city and date | 0 | Nothing to remove |
| C3 | Negative values, or AQI that does not match its bucket | 0 | Nothing to fix |
| C4 | Ahmedabad CO identical to NO | 1,317 of 1,400 readings | Blanked all Ahmedabad CO |
| C5 | A pollutant at exactly 0 for 5+ days in a row | 10,032 readings | Blanked: the sensor was most likely offline |
| C6 | The same non-zero value for 5+ days in a row | 1,505 readings | Blanked: stuck sensor |
| C7 | PM2.5 larger than PM10 (not physically possible) | 256 rows | Flagged and kept, since either value could be wrong |
| C8 | AQI above 500, the top of the scale | 543 rows, 412 of them Ahmedabad | Original kept; capped copy added |
| C9 | Blank AQI | 4,681 rows | Left blank, never filled with 0 |

I also corrected two misspelled city names in `stations.csv` (Bhiwadi, Muzaffarnagar).

**Three versions of AQI are kept:**

- `AQI`: as reported. It is used to match the check values in the task list.
- `AQI_clean`: capped at 500.
- `AQI_final`: the same as `AQI_clean`, except for Ahmedabad, where AQI is recalculated without CO from the [CPCB breakpoints](https://ies.gov.in/arthapedia/concept/national-air-quality-index). Use this one to rank cities.

**Added columns:** Year, Month, MonthName, Season, Is_Poor, Ahmedabad_CO_issue, PM_flag.

![Coverage](figures/01_data_coverage.png)

## Step 2: Analysis, basic to advanced

### Level 1: Describe the data
Part A has 6,279 rows. AQI is blank on 30% of them and PM10 on 73%. The average AQI is 203.5 and the median 159, so a few extreme days pull the average up. Moderate is the most common band (1,796 days). Mumbai has no AQI at all in this period.

### Level 2: Compare cities, months and years

| City (2015-16) | Average AQI reported | Average AQI corrected | Poor or worse days | Days with an AQI |
|---|---|---|---|---|
| Delhi | 299 | 297 | 81% | 100% |
| Patna | 272 | 270 | 62% | 71% |
| Gurugram | 227 | 224 | 54% | 59% |
| Lucknow | 224 | 223 | 46% | 84% |
| Ahmedabad | 311 | 148 | 75% | 52% |
| Chennai | 143 | 143 | 13% | 83% |
| Hyderabad | 133 | 132 | 11% | 84% |
| Bengaluru | 109 | 109 | 5% | 87% |
| Visakhapatnam | 104 | 104 | 0% | 91% |
| Mumbai | no data | no data | no data | 0% |

Ahmedabad's share of Poor days is based on the faulty reported AQI, so do not use it.

- **Season:** January (290) is the worst month in Part A and November (242) in Part B. August is cleanest in Part A (145) and July in Part B (112).
- **Where:** the winter spike is strongest in the northern plains and the east. Chennai and Bengaluru barely change through the year.

![Heat map](figures/03_city_month_heatmap.png)

### Level 3: Relationships and tests

| Question | Test | Result |
|---|---|---|
| Is winter worse than monsoon? | Welch t-test on days | 266 vs 147, p < 0.001 |
| Same question, one value per city | Paired t-test, 9 cities | 271 vs 139, p = 0.013 |
| Did AQI change from 2015 to 2016? | Paired t-test, 7 cities | p = 0.45, no clear change |
| Does PM2.5 move with AQI? | Correlation | r = 0.76 (0.86 without Ahmedabad) |
| Does PM10 move with AQI? | Correlation | r = 0.88 |

**A correction to the project guide.** The guide says Patna improved 28% and Lucknow got 20% worse. Those figures compare different months: Patna's 2015 AQI starts in October, the polluted season, and Lucknow's has no January or February, two of the worst months. Using only months that both years have, Patna is 7% **worse** and Lucknow 5% worse.

![PM and AQI](figures/04_pm_vs_aqi.png)

### Level 4: Events
- **Delhi smog, 1-10 November:** PM2.5 averaged 446 in 2016 against 239 in 2015 (+87%). AQI peaked at 716 on 7 November 2016. Delhi had 85 Severe days in 2016 and 33 in 2015.
- **Diwali night 2016:** PM2.5 rose from 172 at 6 pm to 759 at 3 am.
- **Hour of day in Delhi:** PM2.5 is highest at midnight (152) and lowest at 4-5 pm (93).
- **Lockdown, 25 March to 31 May:** averaged over all rows, PM2.5 fell 44%, NO2 44% and AQI 43% against 2019.

![Delhi smog](figures/05_delhi_smog_2016.png)
![Hour of day](figures/06_delhi_hour_of_day.png)
![Lockdown](figures/08_lockdown.png)

### Level 5: Fair trends
The simple yearly average falls from 212 (2015) to 114 (2020), which overstates the improvement for two reasons: cleaner cities join later, and 2020 stops on 1 July, before the bad months.

- **Same city, same month (regression):** AQI was 25% lower in 2019 than in 2015 (95% interval 13% to 36%).
- **Delhi, January to June only:** 306 in 2015, 246 in 2019, 182 in 2020.
- **Lockdown, same 19 cities:** 2020 was already 19% below 2019 before 25 March, and 37% below during the lockdown window. The extra fall is 23% (95% interval 11% to 33%).

![Trend](figures/07_six_year_trend.png)

### Level 6: Which pollutant sets the AQI
AQI is the highest of the pollutant sub-indices. PM2.5 sets it on 44% of days, PM10 on 39% and CO on 11%. Where both PM sensors work, PM10 leads (54% against 31%). Many cities have no PM10 data, so PM2.5 is over-counted there.

### Level 7: Groups of cities
K-means finds Delhi, Patna, Gurugram, Lucknow and Kolkata as a high-pollution group with a strong winter peak. Ahmedabad stands alone because of high NO2 and SO2. The groups are weakly separated (silhouette 0.40), so treat them as a rough guide.

### Level 8: Next-day forecast
Trained on 2015-2018, tested on 2019, Ahmedabad left out.

| Test set | Model | Average error (AQI points) | Poor days caught | Alerts that were right |
|---|---|---|---|---|
| All cities | Same as today | 23.4 | 80% | 81% |
| All cities | Gradient boosting | **18.5** | 84% | 87% |
| Delhi | Same as today | 36.2 | 85% | 85% |
| Delhi | Gradient boosting | **28.4** | 92% | 88% |

![Forecast](figures/09_forecast_delhi_2019.png)

## Step 3: Checks
The Tests sheet compares the workbook with 53 values, nearly all from the project guide and task list. **All 53 match.** The dashboard was also tested with Delhi and 2016 selected: its average AQI (301), share of Poor days (76%) and Severe days (23.2%) match a separate calculation from the raw file.

## Recommendations
1. Start winter action plans in Delhi, Patna, Gurugram and Lucknow in October.
2. Give Delhi a late-October emergency plan triggered by the next-day forecast.
3. Put dust and fine-particle control first.
4. Fix Ahmedabad's CO feed and republish its AQI. Do not rank the city until then.
5. Set a 90% data-completeness target and add PM10 and NH3 sensors where they are missing.
6. Compare years using the same cities and the same months.

## Limits
- Ahmedabad's corrected AQI is an estimate. On other cities the same method is off by 25 points on average and reads 11 points low.
- The 5-day rule for stuck or offline sensors is my choice. Very low real readings rounded to 0 could be blanked too.
- Days close together are alike, so p-values based on days look stronger than they are. The city-level tests are safer.
- Only seven cities have 2015 AQI data, so the long trend rests on few cities.
- Weather is not in the data. The lockdown figure may include some weather effect.

## Differences from the task list
- **Part A is inside the Excel workbook, not a Google Sheet.** To get one, upload the workbook to Google Drive and open it with Google Sheets.
- **The Pivots sheet uses live formulas instead of PivotTables,** and the dashboard uses drop-down lists instead of slicers. To add slicers, select the Clean sheet data and choose Insert > PivotTable, then PivotTable Analyze > Insert Slicer.
- **`city_hour` was analysed in Python,** not loaded into the Excel Data Model.

## Run it again
Download `city_hour.csv` and `station_hour.csv` from Kaggle into the `data` folder, then:

```bash
pip install pandas numpy scipy statsmodels scikit-learn matplotlib openpyxl
python code/01_clean.py data data_clean
python code/02_analyse.py data data_clean tables
python code/03_figures.py data_clean tables figures data
python code/04_build_workbook.py data data_clean tables AirQuality_Analysis.xlsx
```

Excel fills in the formulas when you open the new workbook.

## Source
Central Pollution Control Board (CPCB) data, compiled on Kaggle as [Air Quality Data in India](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india).

India map in the dashboard: MapSVG, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), simplified.
