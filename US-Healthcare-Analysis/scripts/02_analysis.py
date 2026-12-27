"""STEP 2 - ANALYSIS, basic -> advanced.  Writes output/results.json and charts/*.png
Run from the project folder:  python scripts/02_analysis.py"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, silhouette_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests
from statsmodels.tsa.holtwinters import ExponentialSmoothing

R = {}
df = pd.read_csv("data/healthcare_clean.csv", parse_dates=["Date of Admission", "Discharge Date"],
                 keep_default_na=True)
df = df.rename(columns={"Medical Condition": "Condition", "Insurance Provider": "Insurer",
                        "Admission Type": "AdmType", "Test Results": "Result", "Billing Amount": "Bill",
                        "Blood Type": "Blood", "Room Number": "Room", "Date of Admission": "Adm"})
uniq = df[df.Is_Near_Duplicate == 0]

# ---------- LEVEL 1: BASIC ----------
def kpis(x):
    days = (x.Adm.max() - x.Adm.min()).days + 1
    return dict(admissions=len(x), revenue=x.Billing_Valid.sum(), refunds=x.Bill[x.Is_Refund == 1].sum(),
                avg_bill=x.Billing_Valid.mean(), median_bill=x.Billing_Valid.median(), avg_los=x.LOS_Days.mean(),
                avg_age=x.Age.mean(), pct_emergency=(x.AdmType == "Emergency").mean(),
                pct_abnormal=(x.Result == "Abnormal").mean(), beds=x.LOS_Days.sum() / days,
                age_min=int(x.Age.min()), age_max=int(x.Age.max()), under18=int((x.Age < 18).sum()))
R["kpi"], R["kpi_unique"] = kpis(df), kpis(uniq)
desc = {}
for c in ["Age", "Billing_Valid", "LOS_Days"]:
    s = df[c].dropna(); q1, q3 = s.quantile([.25, .75])
    desc[c] = dict(n=len(s), mean=s.mean(), median=s.median(), sd=s.std(), min=s.min(), max=s.max(), q1=q1, q3=q3,
                   skew=s.skew(), kurtosis=s.kurt(),
                   outliers=int(((s < q1 - 1.5 * (q3 - q1)) | (s > q3 + 1.5 * (q3 - q1))).sum()))
R["describe"] = desc

# ---------- LEVEL 2: INTERMEDIATE ----------
R["corr"] = df[["Age", "Billing_Valid", "LOS_Days", "Room"]].corr().to_dict()
full = df[df.Year.between(2020, 2023)]
R["by_year"] = df.groupby("Year").size().to_dict()
def season(x):
    x = x[x.Year.between(2020, 2023)]
    obs = x.groupby("Month").size()
    days = pd.Series(pd.date_range("2020-01-01", "2023-12-31")).dt.month.value_counts().sort_index()
    c = stats.chisquare(obs, len(x) * days / days.sum())
    rate = obs / days
    return dict(chi2=c.statistic, p=c.pvalue, rate=rate.to_dict(), swing=(rate.max() - rate.min()) / rate.mean())
R["season"], R["season_unique"] = season(df), season(uniq)

# ---------- LEVEL 3: STATISTICAL TESTS + EFFECT SIZE ----------
CATS = ["Condition", "Insurer", "AdmType", "Medication", "Gender", "Blood", "Age_Group", "Result"]
def tests(x):
    out = []
    for y, lab in [("Billing_Valid", "Bill"), ("LOS_Days", "LOS")]:
        for c in CATS:
            v = x.dropna(subset=[y]); g = [s.values for _, s in v.groupby(c)[y]]
            f = stats.f_oneway(*g); m = v[y].mean()
            eta = sum(len(s) * (s.mean() - m) ** 2 for s in g) / ((v[y] - m) ** 2).sum()
            means = [s.mean() for s in g]
            out.append(dict(test=f"{lab} by {c}", method="ANOVA", stat=f.statistic, p=f.pvalue, effect="eta2", size=eta,
                            low=min(means), high=max(means), gap=(max(means) - min(means)) / m,
                            kruskal_p=stats.kruskal(*g).pvalue))
    for a, b in [("Result", "Condition"), ("Result", "Medication"), ("Result", "AdmType"), ("Result", "Insurer"),
                 ("Condition", "Medication"), ("Condition", "Insurer"), ("Condition", "Gender"), ("Condition", "Age_Group")]:
        t = pd.crosstab(x[a], x[b]); c = stats.chi2_contingency(t)
        out.append(dict(test=f"{a} vs {b}", method="Chi-square", stat=c[0], p=c[1], effect="Cramer V",
                        size=np.sqrt(c[0] / (len(x) * (min(t.shape) - 1)))))
    for a, b in [("Age", "Billing_Valid"), ("LOS_Days", "Billing_Valid"), ("Age", "LOS_Days")]:
        v = x[[a, b]].dropna(); r = stats.pearsonr(v[a], v[b])
        out.append(dict(test=f"{a} vs {b}", method="Pearson r", stat=r[0], p=r[1], effect="r", size=r[0]))
    t = pd.DataFrame(out); t["p_adj"] = multipletests(t.p, method="fdr_bh")[1]
    return t
T, U = tests(df), tests(uniq)
T["p_unique"], T["p_adj_unique"] = U.p, U.p_adj
R["tests"] = T.replace({np.nan: None}).to_dict("records")
e, l = (df.LOS_Days[df.AdmType == k] for k in ("Emergency", "Elective"))
tt = stats.ttest_ind(e, l, equal_var=False)
R["ttest"] = dict(mean_em=e.mean(), mean_el=l.mean(), t=tt.statistic, p=tt.pvalue,
                  d=(e.mean() - l.mean()) / np.sqrt((e.var() + l.var()) / 2))
# smallest bill gap between two conditions that this sample detects with 80% power
nn = df.Billing_Valid.notna().sum() / 6
R["mde_condition"] = (stats.norm.ppf(.975) + stats.norm.ppf(.8)) * df.Billing_Valid.std() * np.sqrt(2 / nn)

# ---------- LEVEL 4: ADVANCED ----------
# 4a multiple regression
f = "Billing_Valid ~ Age + LOS_Days + C(Gender)+C(Condition)+C(Insurer)+C(AdmType)+C(Medication)+C(Result)+C(Year)"
ols = smf.ols(f, uniq.dropna(subset=["Billing_Valid"])).fit()
R["ols"] = dict(r2=ols.rsquared, adj=ols.rsquared_adj, f_p=ols.f_pvalue, n=int(ols.nobs),
                sig=int((ols.pvalues.drop("Intercept") < .05).sum()), terms=len(ols.params) - 1)

# 4b classification, random split vs group split (shows leakage from near-duplicates)
X = pd.get_dummies(df[["Age", "Bill", "LOS_Days", "Room", "Gender", "Blood", "Condition", "Insurer", "AdmType", "Medication"]]).astype(float)
y = df.Result
def score(tr, te):
    o = {}
    sc = StandardScaler().fit(X.iloc[tr])
    o["Baseline (most common)"] = accuracy_score(y.iloc[te], DummyClassifier().fit(X.iloc[tr], y.iloc[tr]).predict(X.iloc[te]))
    o["Logistic regression"] = accuracy_score(y.iloc[te], LogisticRegression(max_iter=500).fit(sc.transform(X.iloc[tr]), y.iloc[tr]).predict(sc.transform(X.iloc[te])))
    rf = RandomForestClassifier(200, n_jobs=-1, random_state=42).fit(X.iloc[tr], y.iloc[tr])
    pred = rf.predict(X.iloc[te]); o["Random forest"] = accuracy_score(y.iloc[te], pred)
    seen = df.Record_Group.iloc[te].isin(set(df.Record_Group.iloc[tr])).values
    ok = pred == y.iloc[te].values
    o["_twin_share"] = seen.mean()
    if seen.any(): o["_acc_twin"], o["_acc_new"] = ok[seen].mean(), ok[~seen].mean()
    return o
tr, te = train_test_split(np.arange(len(df)), test_size=.2, random_state=42, stratify=y)
R["ml_random"] = score(tr, te)
tr, te = next(GroupShuffleSplit(1, test_size=.2, random_state=42).split(X, y, df.Record_Group))
R["ml_group"] = score(tr, te)

# 4c clustering, compared with pure random noise
Z = StandardScaler().fit_transform(uniq[["Age", "Bill", "LOS_Days"]])
N = np.random.default_rng(42).uniform(size=Z.shape); N = StandardScaler().fit_transform(N)
sil = lambda A, k: silhouette_score(A, KMeans(k, n_init=5, random_state=42).fit_predict(A), sample_size=8000, random_state=42)
R["clusters"] = {k: dict(data=sil(Z, k), noise=sil(N, k)) for k in range(2, 7)}

# 4d forecasting: hold out the last 12 full months (May 2023 - Apr 2024)
m = df.groupby(pd.Grouper(key="Adm", freq="MS")).size()["2019-06":"2024-04"]
dim = pd.Series(m.index.days_in_month, m.index)
trn, tst = m[:-12], m[-12:]
hw = ExponentialSmoothing(trn.astype(float), trend="add", seasonal="add", seasonal_periods=12).fit()
P = {"Average daily rate x days": trn.sum() / dim[:-12].sum() * dim[-12:],
     "Naive (last month)": pd.Series(trn.iloc[-1], tst.index),
     "Seasonal naive (same month last year)": pd.Series(trn[-12:].values, tst.index),
     "Holt-Winters": hw.forecast(12)}
R["forecast_mape"] = {k: float((abs(v - tst) / tst).mean()) for k, v in P.items()}
rate, resid = m.sum() / dim.sum(), (m - m.sum() / dim.sum() * dim).std()
fut = pd.date_range("2024-05-01", periods=12, freq="MS")
R["forecast"] = [dict(month=d.strftime("%Y-%m"), days=d.days_in_month, low=rate * d.days_in_month - 1.96 * resid,
                      mid=rate * d.days_in_month, high=rate * d.days_in_month + 1.96 * resid) for d in fut]
R["daily_rate"], R["resid_sd"] = rate, resid
sl = stats.linregress(np.arange(len(m)), m / dim); R["trend"] = dict(slope_per_month=sl.slope, p=sl.pvalue, total_change=sl.slope * (len(m) - 1) / rate)
mu = uniq.groupby(pd.Grouper(key="Adm", freq="MS")).size()["2019-06":"2024-04"]
su = stats.linregress(np.arange(len(mu)), mu / dim); R["trend_unique"] = dict(p=su.pvalue, total_change=su.slope * (len(mu) - 1) / (mu.sum() / dim.sum()))
json.dump(R, open("output/results.json", "w"), indent=1, default=float)

# ---------- CHARTS ----------
INK, SUB, GRID = "#191919", "#666666", "#e7e7e7"
BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#c2c2c2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB, "axes.titlecolor": INK,
                     "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.axisbelow": True, "grid.color": GRID, "figure.dpi": 140})
def save(name): plt.tight_layout(); plt.savefig(f"charts/{name}.png"); plt.close()

fig, ax = plt.subplots(1, 3, figsize=(12, 3.8))
for a, (c, t, b) in zip(ax, [("Age", "Age (years)", np.arange(10, 95, 5)), ("Billing_Valid", "Bill ($)", np.arange(0, 55001, 5000)), ("LOS_Days", "Length of stay (days)", np.arange(.5, 31, 1))]):
    a.hist(df[c].dropna(), bins=b, color=BLUE, edgecolor="white", linewidth=1); a.set_xlabel(t); a.grid(axis="y")
ax[0].set_ylabel("Admissions"); ax[0].set_title("Flat, not bell-shaped: the data is randomly generated")
ax[1].xaxis.set_major_formatter(lambda v, _: f"{v/1000:.0f}k"); save("01_distributions")

fig, ax = plt.subplots(1, 3, figsize=(12, 4), sharex=True)
for a, c, t in zip(ax, ["Condition", "Insurer", "AdmType"], ["Average bill by condition", "By insurer", "By admission type"]):
    s = df.groupby(c).Billing_Valid.mean().sort_values(); a.barh(s.index, s, color=BLUE, height=.6); a.set_title(t); a.set_xlim(0, 31000)
    for i, v in enumerate(s): a.text(v + 400, i, f"${v:,.0f}", va="center", color=INK, fontsize=10)
    a.xaxis.set_major_formatter(lambda v, _: f"${v/1000:.0f}k"); a.grid(axis="x")
save("02_average_bill")

fig, a = plt.subplots(figsize=(11, 4)); mm = df.groupby(pd.Grouper(key="Adm", freq="MS")).size()
a.plot(m.index, m, color=BLUE, lw=2); a.scatter([mm.index[0], mm.index[-1]], [mm.iloc[0], mm.iloc[-1]], color=GREY, s=50, zorder=3)
for i, h in ((0, "left"), (-1, "right")): a.annotate("partial month", (mm.index[i], mm.iloc[i]), xytext=(0, -15), textcoords="offset points", ha=h, color=SUB, fontsize=9)
a.set_ylim(0, 1150); a.set_ylabel("Admissions per month"); a.grid(axis="y"); a.set_title("Admissions are steady, with no growth and no clear season"); save("03_monthly_trend")

ct = pd.crosstab(df.Condition, df.Result, normalize="index")[["Normal", "Abnormal", "Inconclusive"]]
fig, a = plt.subplots(figsize=(10, 4.2)); left = np.zeros(6)
for c, k in zip(ct, [BLUE, ORANGE, AQUA]):
    a.barh(ct.index, ct[c], left=left, color=k, edgecolor="white", linewidth=2, label=c, height=.65)
    for i, v in enumerate(ct[c]): a.text(left[i] + v / 2, i, f"{v:.1%}", ha="center", va="center", color=INK, fontsize=10)
    left += ct[c].values
a.xaxis.set_visible(False); a.spines[["bottom", "left"]].set_visible(False); a.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.02))
a.set_title("Test results split into thirds for every condition"); save("04_test_results")

fig, a = plt.subplots(figsize=(9, 4.4)); w = .36; names = ["Baseline (most common)", "Logistic regression", "Random forest"]
for j, (k, lab, col) in enumerate([("ml_random", "Random split (copies leak)", ORANGE), ("ml_group", "Grouped split (honest)", BLUE)]):
    v = [R[k][n] for n in names]; b = a.bar(np.arange(3) + (j - .5) * (w + .02), v, w, color=col, label=lab)
    for q, z in zip(b, v): a.text(q.get_x() + w / 2, z + .008, f"{z:.1%}", ha="center", color=INK, fontsize=10)

a.set_xticks(range(3), names); a.set_ylim(0, .55); a.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}"); a.grid(axis="y"); a.legend(frameon=False, loc="upper left")
a.set_ylabel("Test accuracy"); a.set_title("Near-duplicate rows make a useless model look useful"); save("05_model_leakage")

fig, a = plt.subplots(figsize=(9, 6.2)); t = T[T.method == "ANOVA"].iloc[::-1].copy()
for x_, y_ in {"LOS": "Stay", "AdmType": "admission type", "Age_Group": "age group", "Result": "test result", "Blood": "blood type", "Condition": "condition", "Insurer": "insurer", "Medication": "medication", "Gender": "gender"}.items(): t["test"] = t.test.str.replace(x_, y_)
a.scatter(t.p, t.test, color=ORANGE, s=60, label="54,966 rows (brief)"); a.scatter(t.p_unique, t.test, color=BLUE, s=60, label="50,000 unique admissions")
a.axvline(.05, color=INK, lw=1, ls="--"); a.text(.052, -.35, "p = 0.05", color=INK, fontsize=9); a.set_xscale("log"); a.minorticks_off(); a.set_xticks([.05, .1, .2, .5, 1], ["0.05", "0.1", "0.2", "0.5", "1"]); a.grid(axis="x"); a.set_xlabel("p-value (log scale); left of the line = significant"); a.legend(frameon=False, loc="upper center", bbox_to_anchor=(.4, -.12), ncol=2)
a.set_title("The one significant result disappears without the copies"); save("06_pvalues")

fig, a = plt.subplots(figsize=(11, 4)); F = pd.DataFrame(R["forecast"]); fx = pd.to_datetime(F.month)
a.plot(m.index, m, color=BLUE, lw=2, label="Actual"); a.fill_between(fx, F.low, F.high, color=ORANGE, alpha=.2, lw=0, label="95% range"); a.plot(fx, F.mid, color=ORANGE, lw=2, label="Forecast")
a.set_ylim(0, 1150); a.grid(axis="y"); a.set_ylabel("Admissions per month"); a.legend(frameon=False, ncol=3, loc="lower left"); a.set_title("Next 12 months: expect the same level"); save("07_forecast")
print(json.dumps({k: v for k, v in R.items() if k not in ("tests", "forecast", "corr")}, indent=0, default=float)); print(T.drop(columns=["effect"]).to_string())
