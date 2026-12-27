# COVID-19 Analysis: three years in data

How the pandemic spread, when it peaked, how deadly it was in different places, and what happened in India, using daily data from 22 January 2020 to 9 March 2023.

**Tools:** Python (pandas, SciPy, statsmodels, Matplotlib, Plotly)  **Data:** [Johns Hopkins CSSE](https://github.com/CSSEGISandData/COVID-19) (CC BY 4.0)  **Brief:** [08_COVID19_Analysis](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/08_COVID19_Analysis)

## Main results

1. **676.6 million cases and 6.88 million deaths** were reported worldwide.
2. **The biggest wave was not the deadliest.** Cases peaked on 24 January 2022 at 3.4 million a day. Deaths peaked a year earlier, on 26 January 2021, at 14,855 a day.
3. **Reported deaths per 100 cases fell from 2.27 in 2020 to 0.33 in 2022.**
4. **India's Delta wave was far deadlier than Omicron:** 1.30 deaths per 100 cases against 0.53. Delta peaked at 391,000 cases a day on 8 May 2021.
5. **Deaths follow cases by about two to three weeks.** The lag was 13 days in India's Delta wave and 17 to 23 days in two US waves.

![World waves](charts/01_world_waves.png)
![India](charts/05_india.png)

## Why look at one wave at a time?

Over the whole three years, daily cases and deaths barely correlate (r = 0.19), because Omicron had huge case counts and few deaths. Inside a single wave the link is very strong (r = 0.90 to 0.96), and the delay becomes clear.

![Lag](charts/08_lag.png)

## Countries and US states

| Measure | Highest |
|---|---|
| Cases | US 103.8M, India 44.7M, France 39.9M |
| Deaths | US 1.12M, Brazil 699k, India 531k |
| Deaths per million people | Peru 6,658, Bulgaria 5,502, Hungary 5,048 |
| Deaths per 100 cases (over 1M cases) | Peru 4.89, Mexico 4.45, Ecuador 3.41 |
| US states, deaths per 100,000 | Arizona 455, Oklahoma 454, Mississippi 449 |

![World map](charts/10_world_map.png)

Interactive maps: download [`outputs/world_deaths_map.html`](outputs/world_deaths_map.html) or [`outputs/world_cases_animated.html`](outputs/world_cases_animated.html) and open them in a browser.

## Data problems found and handled

| Problem | What was done |
|---|---|
| Running totals, one column per day | Reshaped to daily numbers |
| 171 negative daily case counts (corrections) | Set to 0 |
| "Recovered" drops to zero on 5 August 2021 | Not used, so no "active cases" |
| Deaths above cases in North Korea, Sudan and the UK | Left out of fatality rankings |
| Utah reports many counties through health districts | Shown as missing on the county map, not as zero deaths |
| Reporting spikes, such as China in January 2023 | Labelled, not removed |

## Statistical tests

| Question | Test | Result |
|---|---|---|
| Was fatality the same in 2020 and 2022? | Two-proportion z | No: 2.27% vs 0.33% |
| Are county death rates equal across US states? | Kruskal-Wallis, 3,097 counties | No: p ≈ 5e-162, ε² = 0.29 |
| How fast did India's Delta wave grow? | Log-linear fit, Mann-Kendall | +6.4% a day, doubling every 11 days |

## Recommendations

1. **Track deaths and hospital use, not only cases.** Case counts were a poor guide in 2022.
2. **Use the two-to-three-week delay** as warning time for hospitals.
3. **Keep definitions stable,** and publish population figures with the data.
4. **Record deaths by county everywhere,** so gaps like Utah's do not look like good news.

## Files

| File | What it holds |
|---|---|
| [`covid_analysis.ipynb`](covid_analysis.ipynb) | Full analysis with checks, charts and tests |
| `data/` | JHU files, population lookup, US county boundaries |
| `charts/` | 10 charts |
| `outputs/` | Interactive maps, country and state tables, test results |

## Run it

```bash
pip install -r requirements.txt
jupyter lab covid_analysis.ipynb
```

## Limitations

- These are **reported** numbers. Testing and death registration differ between countries, so rankings partly show how well each one counted.
- The drop in fatality has several possible causes (vaccines, earlier infection, milder variants, more testing). This data cannot separate them.

**Credit:** COVID-19 Data Repository by the Center for Systems Science and Engineering (CSSE) at Johns Hopkins University.
