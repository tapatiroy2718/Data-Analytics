"""Validate the model, compute every number in the README, and draw a preview of the four report pages.

Run from the repository folder: python scripts/02_analyse.py
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
M, OUT, CH = ROOT / "data_model", ROOT / "outputs", ROOT / "charts"
OUT.mkdir(exist_ok=True), CH.mkdir(exist_ok=True)
fact, flat = pd.read_csv(M / "Fact.csv"), pd.read_csv(M / "it_spend_flat.csv")
raw = pd.read_csv(ROOT / "data" / "Fact.csv")
real = flat[flat.LineType != "Placeholder"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
R = {}

# ---------- 1. validation tests ----------
S = flat[["Actual", "Plan", "LE1", "LE2", "LE3"]].sum()
rawS = raw.groupby("Scenario ID").Value.sum()
tests = {
    "Actual = $858.4M and equals the raw file": abs(S.Actual - rawS[1]) < 1 and round(S.Actual / 1e6, 1) == 858.4,
    "Plan = $811.0M and equals the raw file": round(S.Plan / 1e6, 1) == 811.0 and abs(S.Plan - rawS[pd.read_csv(ROOT / "data" / "Scenario.csv").set_index("Scenario")["Scenario ID"]["Plan"]]) < 1,
    "IT areas add up to the total": abs(flat.groupby("ITArea").Actual.sum().sum() - S.Actual) < 1,
    "Placeholder = -$84.0M, all in the plan": round((S.Plan - real.Plan.sum()) / 1e6, 1) == -84.0 and flat[flat.LineType == "Placeholder"].Actual.abs().sum() == 0,
    "Adding all scenarios gives a meaningless $4.2B": round(fact.Value.sum() / 1e9, 1) == 4.2,
    "December year-to-date equals the full year": abs(flat.groupby("MonthNo").Actual.sum().cumsum()[12] - S.Actual) < 1,
    "No blanks in the flat table": flat.drop(columns=["LE1", "LE2", "LE3"]).notna().all().all(),
}
for k, v in tests.items():
    print("PASS" if v else "FAIL", "|", k)
assert all(tests.values())
pd.Series({k: "PASS" for k in tests}, name="Result").rename_axis("Test").to_csv(OUT / "validation_tests.csv")


def av(by, d=flat):
    t = d.groupby(by)[["Actual", "Plan"]].sum() / 1e6
    t["Variance"] = t.Actual - t.Plan
    t["Variance %"] = (t.Variance / t.Plan.where(t.Plan.abs() > 1e-9) * 100)
    return t


# ---------- 2. variance, as reported and on real cost lines ----------
for by in ["ITArea", "BusinessArea", "Region", "CostGroup", "MonthNo"]:
    a, b = av(by), av(by, real)
    a.join(b, rsuffix=" (real)", how="left").round(2).to_csv(OUT / f"variance_by_{by}.csv")
R["total"] = {k: round(v / 1e6, 1) for k, v in S.items()}
R["variance"] = [round((S.Actual - S.Plan) / 1e6, 1), round((S.Actual / S.Plan - 1) * 100, 1)]
R["variance_real"] = [round((real.Actual.sum() - real.Plan.sum()) / 1e6, 1), round((real.Actual.sum() / real.Plan.sum() - 1) * 100, 1), round(real.Plan.sum() / 1e6, 1)]
R["area_real"] = av("ITArea", real).round(1).to_dict("index")
R["area_reported"] = av("ITArea").round(1).to_dict("index")
R["december_real"] = av("MonthNo", real).loc[12].round(1).to_dict()

# concentration: which sub-areas really overspent?
sub = av(["ITArea", "ITSubArea"], real).Variance.sort_values(ascending=False)
over = sub[sub > 0]
R["overspend"] = {"sub_areas_over": len(over), "of": len(sub), "total": round(over.sum(), 1), "top3_share": round(over.head(3).sum() / over.sum() * 100, 1), "top3": {k[1]: round(v, 1) for k, v in over.head(3).items()}}
sub.rename("Variance $M").round(2).to_csv(OUT / "subarea_variance_real.csv")

# ---------- 3. forecasts: score only the months they had to predict ----------
rows = []
cell = real.groupby(["ITArea", "MonthNo"])[["Actual", "Plan", "LE1", "LE2", "LE3"]].sum()
month = real.groupby("MonthNo")[["Actual", "Plan", "LE1", "LE2", "LE3"]].sum()
for le in ["Plan", "LE1", "LE3", "LE2"]:
    known = 0 if le == "Plan" else {"LE1": 3, "LE3": 6, "LE2": 9}[le]
    assert le == "Plan" or ((month[le] / month.Actual - 1).abs().loc[:known] < .005).all()  # these months repeat the actuals
    f = cell[cell.index.get_level_values(1) > known]
    rows.append([le, known, round((flat[le].sum() / S.Actual - 1) * 100, 1), round(((f[le] - f.Actual).abs() / f.Actual.abs()).mean() * 100, 1), round((month[le][12] / month.Actual[12] - 1) * 100, 1)])
F = pd.DataFrame(rows, columns=["Forecast", "Months already known", "Full-year error %", "Average error % in predicted months", "December error %"])
F.to_csv(OUT / "forecast_accuracy.csv", index=False)
R["forecast"] = F.to_dict("records")

# ---------- 4. accountability ----------
vp = av("VP")
# One internal transfer moves cost between four VPs and nets to zero
adj = flat[flat.LineType == "Internal transfer"].groupby("VP").Actual.sum() / 1e6
adj = adj[adj.abs() > .001]
assert abs(adj.sum()) < 1e-3
R["vp"] = {"n": len(vp), "over_50k": int((vp.Variance > .05).sum()), "no_plan": int(((vp.Plan.abs() < 1e-9) & (vp.Actual.abs() >= 5e-5)).sum()), "transfer": adj.round(1).to_dict()}
clean = av("VP", real[real.LineType != "Internal transfer"])
vp["Transfer"] = adj
vp["Variance without transfer or placeholder"] = clean.Variance
vp.fillna({"Transfer": 0}).round(2).sort_values("Variance without transfer or placeholder", ascending=False).to_csv(OUT / "vp_accountability.csv")
rank = clean.sort_values("Variance")
R["vp"]["over_50k_clean"] = int((clean.Variance > .05).sum())
R["vp_top_under"] = rank.Variance.head(3).round(1).to_dict()
R["vp_top_over"] = rank.Variance.tail(5).round(1).to_dict()
json.dump(R, open(OUT / "results.json", "w"), indent=2)
print(json.dumps(R, indent=1))

# ---------- 5. page previews ----------
BLUE, ORANGE, GREY, RED, INK, MUTED, GRID, YEL, AQUA = "#257de0", "#f47230", "#b9bdc4", "#ec4647", "#191919", "#666666", "#e6e6e6", "#f2a600", "#00b894"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID, "axes.titleweight": "bold", "axes.titlesize": 10.5,
                     "axes.titlelocation": "left", "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "xtick.color": MUTED, "ytick.color": MUTED, "legend.frameon": False})
NOTE = "Preview drawn in Python from the same data model.  Data provided by obviEnce (www.obvience.com). obviEnce ©"


def page(title, cards, grid):
    fig = plt.figure(figsize=(12.8, 7.8), facecolor="white")
    fig.text(.02, .955, title, fontsize=16, fontweight="bold", color=INK)
    for i, (l, v, n) in enumerate(cards):
        x = .02 + i * .97 / len(cards)
        fig.text(x, .905, l, fontsize=9, color=MUTED); fig.text(x, .855, v, fontsize=18, fontweight="bold", color=INK); fig.text(x, .832, n, fontsize=8, color=MUTED)
    fig.text(.02, .012, NOTE, fontsize=7.5, color=MUTED)
    return fig, fig.add_gridspec(*grid[0], left=grid[1], right=.975, top=.77, bottom=.09, hspace=.5, wspace=grid[2])


def bars(ax, s, title, fmt="{:.1f}", signed=False, color=BLUE):
    b = ax.barh(s.index, s, color=[ORANGE if v > 0 else BLUE for v in s] if signed else color, height=.66)
    ax.bar_label(b, [fmt.format(v) for v in s], padding=3, fontsize=8.5); ax.set_title(title); ax.set_xticks([]); ax.grid(False); ax.margins(x=.2); ax.axvline(0, color=GREY, lw=1); ax.spines["bottom"].set_visible(False)


vA = real.Actual.sum() / 1e6; vP = real.Plan.sum() / 1e6
mR, mA = av("MonthNo", real), av("MonthNo")
fig, g = page("1. Executive overview", [("Actual", f"${S.Actual/1e6:.1f}M", "full year 2014"), ("Plan as reported", f"${S.Plan/1e6:.1f}M", "includes a -$84.0M placeholder"), ("Variance as reported", f"+${R['variance'][0]}M", f"+{R['variance'][1]}%"),
                                        ("Plan, real cost lines", f"${vP:.1f}M", "placeholder removed"), ("Variance, real cost lines", f"-${-R['variance_real'][0]}M", f"{R['variance_real'][1]}%")], ((2, 2), .1, .25))
ax = fig.add_subplot(g[0, :]); ax.plot(MONTHS, mR.Actual, color=BLUE, lw=2.4, marker="o"); ax.plot(MONTHS, mR.Plan, color=ORANGE, lw=2.4); ax.plot(MONTHS, mA.Plan, color=ORANGE, lw=1.5, ls=":")
ax.text(11.12, mR.Actual[12], "Actual", color=INK, va="center"); ax.text(11.12, mR.Plan[12] + 1, "Plan, real lines", color=INK, va="center"); ax.text(11.12, mA.Plan[12] - 1, "Plan as reported", color=MUTED, va="center"); ax.set_ylim(0, 105); ax.set_xlim(-.3, 12.5); ax.set_title("Monthly spend, $M: December is the real problem")
ax = fig.add_subplot(g[1, 0]); w = av("ITArea").Variance.sort_values(ascending=False); c = 0
for i, (k, v) in enumerate(w.items()): ax.bar(i, v, bottom=c, color=ORANGE if v > 0 else BLUE, width=.62); ax.text(i, c + max(v, 0) + 2, f"{v:+.1f}", ha="center", fontsize=8.5); c += v
ax.bar(len(w), c, color=GREY, width=.62); ax.text(len(w), c + 2, f"{c:+.1f}", ha="center", fontsize=8.5); ax.set_xticks(range(len(w) + 1), [k.replace("Infrastructure", "Infrastr.") for k in w.index] + ["Total"], fontsize=8); ax.set_ylim(0, 98); ax.set_title("Variance as reported, $M: Infrastructure looks 48% over"); ax.grid(axis="x", visible=False)
bars(fig.add_subplot(g[1, 1]), av("ITArea", real).Variance.sort_values(), "Variance on real cost lines, $M: it is only 3% over", "{:+.1f}", True)
fig.savefig(CH / "page1_overview.png", dpi=110); plt.close(fig)

cg = real.groupby("CostGroup").Actual.sum().div(1e6).sort_values()
fig, g = page("2. Where the money goes", [("Largest cost group", "Labor", f"${cg['Labor']:.1f}M, {cg['Labor']/S.Actual*1e8:.0f}% of spend"), ("Largest region", "USA", f"${av('Region').Actual['USA']:.1f}M, {av('Region').Actual['USA']/S.Actual*1e8:.0f}% of spend"), ("Region over plan", "Europe", f"+${av('Region', real).Variance['Europe']:.1f}M, +{av('Region', real)['Variance %']['Europe']:.1f}%"), ("Region with no plan", "Africa & Asia", f"${av('Region').Actual['Africa & Asia']:.1f}M spent")], ((2, 2), .15, .45))
bars(fig.add_subplot(g[0, 0]), cg, "Actual by cost group, $M"); bars(fig.add_subplot(g[0, 1]), real.groupby("CostSubGroup").Actual.sum().div(1e6).nlargest(8)[::-1], "Largest cost sub-groups, $M")
bars(fig.add_subplot(g[1, 0]), av("BusinessArea", real).Variance.sort_values(), "Variance by business area, real lines, $M", "{:+.1f}", True); bars(fig.add_subplot(g[1, 1]), av("Region", real).Variance.sort_values(), "Variance by region, real lines, $M", "{:+.1f}", True)
fig.savefig(CH / "page2_spend.png", dpi=110); plt.close(fig)

fig, g = page("3. Accountability", [("VPs with spend or plan", str(R["vp"]["n"]), ""), ("Over plan by more than $50k", str(R["vp"]["over_50k_clean"]), "transfer and placeholder removed"), ("Spending with no plan", str(R["vp"]["no_plan"]), ""), ("Moved between VPs", f"${-adj.min():.1f}M", "internal transfer, nets to zero")], ((1, 2), .12, .5))
bars(fig.add_subplot(g[0]), pd.concat([rank.Variance.head(8), rank.Variance.tail(8)]), "Largest gaps to plan, $M (transfer and placeholder removed)", "{:+.1f}", True); bars(fig.add_subplot(g[1]), pd.Series(sub.head(10).values[::-1], index=[k[1] for k in sub.head(10).index[::-1]]), "IT sub-areas most over plan, real lines, $M", "{:+.1f}", True)
fig.savefig(CH / "page3_accountability.png", dpi=110); plt.close(fig)

FI = F.set_index("Forecast")
fig, g = page("4. Forecast accuracy", [(f"{n}: error in predicted months", f"{FI.iloc[:, 2][n]:.0f}%", f"{FI.iloc[:, 0][n]} months already known") for n in ["LE1", "LE3", "LE2"]] + [("LE2 full-year error", f"{FI.iloc[:, 1]['LE2']}%", "looks good only because of hindsight")], ((2, 3), .06, .2))
ax = fig.add_subplot(g[0, :]); 
for n, c in [("LE1", AQUA), ("LE3", YEL), ("LE2", ORANGE)]:
    k = FI.iloc[:, 0][n]; ax.plot(range(k - 1, 12), month[n].iloc[k - 1:] / 1e6, color=c, lw=2, label=f"{n}, from the month it starts predicting")
ax.plot(range(12), month.Actual / 1e6, color=BLUE, lw=2.6, marker="o", label="Actual"); ax.set_xticks(range(12), MONTHS); ax.legend(ncol=4, loc="upper left", fontsize=8.5); ax.set_ylim(50, 108); ax.set_title("Every estimate missed the December spike (real cost lines, $M, axis starts at 50)")
for i, n in enumerate(["LE1", "LE3", "LE2"]):
    ax = fig.add_subplot(g[1, i]); k = FI.iloc[:, 0][n]; e = (month[n] / month.Actual - 1) * 100; ax.bar(MONTHS, e, color=[GREY if j < k else (ORANGE if v > 0 else BLUE) for j, v in enumerate(e)]); ax.axhline(0, color=INK, lw=.8); ax.set_ylim(-24, 24); ax.set_title(f"{n}: monthly error % (grey = already known)"); ax.tick_params(axis="x", labelsize=7.5); ax.grid(axis="x", visible=False)
fig.savefig(CH / "page4_forecast.png", dpi=110); plt.close(fig)
