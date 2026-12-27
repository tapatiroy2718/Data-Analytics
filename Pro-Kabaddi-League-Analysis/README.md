# Pro Kabaddi League Analysis: what wins matches?

Ten seasons, 1,064 matches and 12 franchises. This project tests four beliefs about Kabaddi: that attack wins, that home crowds help, that the game has changed, and that teams depend on their stars.

**Tools:** Python (pandas, SciPy, statsmodels, Matplotlib)  **Data:** [kabaddiPy](https://github.com/kabaddiPy/kabaddiPy), Seasons 1 to 10 (2014 to March 2024)  **Brief:** [11_Pro_Kabaddi_League](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/11_Pro_Kabaddi_League)

## Main results

1. **Defence goes with winning more than attack.** Season win % correlates 0.66 with tackle success and 0.29 with raid success. The gap is 0.37 (95% interval 0.05 to 0.68).
2. **There is no measurable home advantage.** Home teams won 46.7% of 336 decisive games (p = 0.25). Compared with their own away results in the same season, teams did 2.7 points worse at home (95% CI −8.4 to +3.1).
3. **The game is higher scoring:** 61.9 points a match in Seasons 1 to 4, and 68.4 in Seasons 5 to 10.
4. **Teams lean on two players.** The top two scorers make 68% of a team's player points. The share is slightly lower in wins (66%) than in losses (69%).
5. **34% of matches are decided by 3 points or fewer.**

![What wins](charts/04_what_wins.png)

## Teams and players

![Teams](charts/02_teams.png)

| All-time top scorers | Points | Matches | Super 10s |
|---|---|---|---|
| Pardeep Narwal | 1,236 | 115 | 65 |
| Maninder Singh | 1,021 | 103 | 53 |
| Rahul Chaudhari | 953 | 113 | 46 |
| Deepak Hooda | 872 | 119 | 31 |
| Pawan Sehrawat | 821 | 88 | 40 |

**A detail that is easy to miss:** Deepak Hooda appears under two names in the data ("Deepak Niwas Hooda" and "Deepak Hooda"). Grouping by name splits his points and drops him from the top five. This project groups by player ID.

## Statistical tests

| Question | Test | Result | Answer |
|---|---|---|---|
| Has scoring changed? | Welch t | 61.9 vs 68.4, p ≈ 2e-16 | Yes, it rose |
| Do home teams win more than half? | Binomial | 46.7%, p = 0.25 | No evidence |
| Do teams do better at home than away? | Wilcoxon, within team-season | −2.7 points, p = 0.37 | No evidence |
| Does the tie rate vary by season? | Chi-square | p = 0.96 | No |
| Are match totals normal? | Shapiro-Wilk | p < 0.001 | No, slightly skewed |

## Recommendations

1. **Invest in defenders.** With both in one model, one standard deviation better tackling goes with 11 more points of win rate, against 5 for raiding.
2. **Develop a third scorer,** so that one injury does not end a season.
3. **Train for the last two minutes,** since one match in three is that close.
4. **Do not plan around home games.**

The two-page version is in [REPORT.md](REPORT.md).

## Files

| File | What it holds |
|---|---|
| [`pkl_eda.ipynb`](pkl_eda.ipynb) | Full analysis: cleaning, validation tests, charts, statistics |
| [`REPORT.md`](REPORT.md) | "What wins Kabaddi matches", a short report |
| `data/` | Match, player and team files |
| `scripts/build_matches.py` | Rebuilds the match files from kabaddiPy's JSON (from the brief's repository) |
| `charts/`, `outputs/` | 4 charts, cleaning log and result tables |

## Run it

```bash
pip install -r requirements.txt
jupyter lab pkl_eda.ipynb
```

## Limitations

- Tackle and raid success percentages are recorded for only 4 of the 10 seasons (48 team-seasons).
- These are correlations. They show what winning teams look like, not what happens if a team changes.
- 16 matches have no venue and are left out of the home test, as is the Season 8 bubble.
