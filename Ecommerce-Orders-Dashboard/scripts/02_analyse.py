"""Validate the model, compute every number in the README, and draw a preview of the four report pages.

Run from the repository folder: python scripts/02_analyse.py
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
M, OUT, CH = ROOT / "data_model", ROOT / "outputs", ROOT / "charts"
OUT.mkdir(exist_ok=True), CH.mkdir(exist_ok=True)
it, o, pr, se = (pd.read_csv(M / f"{n}.csv") for n in ["OrderItems", "Orders", "Products", "Sellers"])
flat = pd.read_csv(M / "orders_flat.csv")
raw_items = pd.read_csv(ROOT / "data" / "olist_order_items_dataset.csv")
o["PurchaseDate"] = pd.to_datetime(o.PurchaseDate); o["YM"] = o.PurchaseDate.dt.to_period("M")
x = it.merge(o, on="OrderKey").merge(pr, on="ProductKey").merge(se, on="SellerKey")
full = o.YM.between("2017-01", "2018-08")
dl = o[o.IsDelivered == 1]
R = {}

# ---------- 1. validation tests ----------
rev = it.Price.sum()
tests = {
    "Revenue = R$13.59M and equals the raw file": round(rev / 1e6, 2) == 13.59 and abs(rev - raw_items.price.sum()) < .01,
    "Orders = 99,441, one row each": len(o) == 99441 and o.OrderKey.is_unique,
    "Joining the dimensions does not multiply rows": len(x) == len(it),
    "Category totals add up, including 'unknown'": abs(x.groupby("Category").Price.sum().sum() - rev) < .01,
    "Late % uses 96,470 delivered orders": len(dl) == 96470,
    "Real customers = 96,096": o.CustomerKey.nunique() == 96096,
    "Flat table keeps revenue and order count": abs(flat.Price.sum() - rev) < .01 and flat.OrderKey.nunique() == 99441 and flat.OrderOnce.sum() == 99441,
    "Flat table keeps the average review": abs(flat.ReviewScoreOnce.mean() - o.ReviewScore.mean()) < 1e-9,
}
for k, v in tests.items():
    print("PASS" if v else "FAIL", "|", k)
assert all(tests.values())
pd.Series({k: "PASS" for k in tests}, name="Result").rename_axis("Test").to_csv(OUT / "validation_tests.csv")

# ---------- 2. results ----------
ov = it.groupby("OrderKey").Price.sum()
R |= {"revenue_m": round(rev / 1e6, 2), "freight_m": round(it.Freight.sum() / 1e6, 2), "orders": len(o), "aov_with_items": round(ov.mean(), 1), "aov_median": round(ov.median(), 1), "aov_all_orders": round(rev / len(o), 1)}
mon = pd.DataFrame({"Orders": o[full].groupby("YM").size(), "Revenue": x[x.YM.between("2017-01", "2018-08")].groupby("YM").Price.sum()}); mon["MoM %"] = mon.Revenue.pct_change() * 100
mon.round(2).to_csv(OUT / "monthly.csv")
jan_aug = x[x.PurchaseDate.dt.month <= 8].groupby(x.PurchaseDate.dt.year).Price.sum()
R["growth_jan_aug"] = round(jan_aug[2018] / jan_aug[2017], 2)
R["h2018"] = {"orders_jan": int(mon.Orders["2018-01"]), "orders_aug": int(mon.Orders["2018-08"]), "revenue_first4": round(mon.Revenue["2018-01":"2018-04"].mean() / 1e3), "revenue_last4": round(mon.Revenue["2018-05":"2018-08"].mean() / 1e3)}
cat = x.groupby("Category").Price.sum().sort_values(ascending=False) / 1e6
st = x.groupby("CustomerState").Price.sum().sort_values(ascending=False) / rev * 100
R["categories"], R["state_share"] = cat.head(5).round(2).to_dict(), st.head(3).round(1).to_dict()
c = o.groupby("CustomerKey").size(); R["repeat_rate"] = round((c > 1).mean() * 100, 1)
pay = pd.read_csv(ROOT / "data" / "olist_order_payments_dataset.csv")
R["payment_records"] = (pay.payment_type.value_counts(normalize=True) * 100).round(1).to_dict(); R["card_installments"] = round(pay[pay.payment_type == "credit_card"].payment_installments.mean(), 1)
R |= {"delivery_mean": round(dl.DeliveryDays.mean(), 1), "delivery_median": int(dl.DeliveryDays.median()), "late_pct": round(dl.IsLate.mean() * 100, 1), "cancel_pct": round(o.Status.isin(["canceled", "unavailable"]).mean() * 100, 1)}
g = dl.dropna(subset=["ReviewScore"]); a, b = g[g.IsLate == 1].ReviewScore, g[g.IsLate == 0].ReviewScore
R["review_late_vs_ontime"] = [round(a.mean(), 2), round(b.mean(), 2)]; R["low_star"] = [round((a <= 2).mean() * 100), round((b <= 2).mean() * 100)]
R["share_of_1_2_star_from_late"] = round((g[g.ReviewScore <= 2].IsLate).mean() * 100, 1)
S = dl.groupby("CustomerState").agg(Orders=("OrderKey", "size"), Days=("DeliveryDays", "mean"), Late=("IsLate", "mean"), Review=("ReviewScore", "mean")); S["Late"] *= 100
S.round(2).sort_values("Late", ascending=False).to_csv(OUT / "delivery_by_state.csv")
R["slowest"] = S.nlargest(3, "Days")[["Days", "Late"]].round(1).to_dict("index"); R["latest"] = S[S.Orders >= 300].nlargest(5, "Late")[["Days", "Late", "Orders"]].round(1).to_dict("index"); R["late_orders_top"] = dl[dl.IsLate == 1].CustomerState.value_counts(normalize=True).head(3).mul(100).round(1).to_dict()
sel = x.groupby("SellerKey").agg(Revenue=("Price", "sum"), Orders=("OrderKey", "nunique")).sort_values("Revenue", ascending=False)
rv = x.drop_duplicates(["SellerKey", "OrderKey"]).groupby("SellerKey").ReviewScore.mean(); sel["Review"] = rv
R["top10pct_sellers"] = round(sel.Revenue.head(int(len(sel) * .1)).sum() / rev * 100, 1); risk = sel[(sel.Orders > 50) & (sel.Review < 3.5)]; R["risk_sellers"] = [len(risk), round(risk.Revenue.sum() / 1e3)]
risk.join(se.set_index("SellerKey")).round(2).to_csv(OUT / "sellers_to_review.csv"); sel.head(50).join(se.set_index("SellerKey")).round(2).to_csv(OUT / "top_sellers.csv")

# ---------- 3. statistical tests ----------
t = stats.ttest_ind(a, b, equal_var=False); u = stats.mannwhitneyu(a, b); d = (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
kw = stats.kruskal(*[q.DeliveryDays.values for _, q in dl.groupby("CustomerState")]); e2 = (kw.statistic - 26) / (len(dl) - 27)
fp = lambda p: "< 1e-300" if p < 1e-300 else f"{p:.1e}"
T = pd.DataFrame([["Late orders get the same reviews", "Welch t (and Mann-Whitney)", f"{a.mean():.2f} vs {b.mean():.2f}", f"Cohen's d = {d:.2f}", fp(max(t.pvalue, u.pvalue)), "Rejected"],
                  ["Delivery time is the same in every state", "Kruskal-Wallis", f"H = {kw.statistic:,.0f}", f"epsilon² = {e2:.2f}", fp(kw.pvalue), "Rejected"]], columns=["Hypothesis (H0)", "Test", "Result", "Effect", "p", "Verdict"])
T.to_csv(OUT / "statistical_tests.csv", index=False); print(T.to_string(index=False))
json.dump(R, open(OUT / "results.json", "w"), indent=2, default=float); print(json.dumps(R, indent=1, default=float))

# ---------- 4. page previews ----------
BLUE, ORANGE, GREY, INK, MUTED, GRID = "#257de0", "#f47230", "#b9bdc4", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID, "axes.titleweight": "bold", "axes.titlesize": 10.5,
                     "axes.titlelocation": "left", "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "xtick.color": MUTED, "ytick.color": MUTED, "legend.frameon": False})


def page(title, cards, shape, left, wsp):
    fig = plt.figure(figsize=(12.8, 7.8), facecolor="white"); fig.text(.02, .955, title, fontsize=16, fontweight="bold", color=INK)
    for i, (l, v, n) in enumerate(cards):
        q = .02 + i * .97 / len(cards); fig.text(q, .905, l, fontsize=9, color=MUTED); fig.text(q, .855, v, fontsize=18, fontweight="bold", color=INK); fig.text(q, .832, n, fontsize=8, color=MUTED)
    fig.text(.02, .012, "Preview drawn in Python from the same data model.  Data: Olist, CC BY-NC-SA 4.0", fontsize=7.5, color=MUTED)
    return fig, fig.add_gridspec(*shape, left=left, right=.975, top=.77, bottom=.115, hspace=.5, wspace=wsp)


def hb(ax, s, title, fmt="{:.2f}", color=BLUE):
    q = ax.barh(s.index.astype(str), s, color=color, height=.66); ax.bar_label(q, [fmt.format(v) for v in s], padding=3, fontsize=8.5); ax.set_title(title); ax.set_xticks([]); ax.grid(False); ax.margins(x=.16); ax.spines["bottom"].set_visible(False)


def vb(ax, s, title, fmt="{:,.0f}", color=BLUE, rot=0):
    q = ax.bar(s.index.astype(str), s, color=color, width=.68); ax.bar_label(q, [fmt.format(v) for v in s], padding=3, fontsize=8); ax.set_title(title); ax.set_yticks([]); ax.grid(False); ax.margins(y=.14); ax.tick_params(axis="x", rotation=rot, labelsize=7 if len(s) > 12 else 9); ax.spines["left"].set_visible(False)


lab = [p.strftime("%b %y") for p in mon.index]
fig, g_ = page("1. Sales overview", [("Revenue", f"R${rev/1e6:.2f}M", f"plus R${R['freight_m']}M freight"), ("Orders", f"{len(o):,}", "Sep 2016 to Oct 2018"), ("Average order", f"R${R['aov_with_items']:.0f}", f"median R${R['aov_median']:.0f}"), ("Customers", f"{o.CustomerKey.nunique():,}", "real people, not order IDs")], (3, 2), .145, .3)
ax = fig.add_subplot(g_[0, :]); ax.plot(lab, mon.Revenue / 1e3, color=BLUE, lw=2.4, marker="o"); ax.set_ylim(0, 1150); ax.set_title("Monthly revenue, R$ thousand"); ax.annotate("Black Friday", (10, mon.Revenue["2017-11"] / 1e3), xytext=(0, 8), textcoords="offset points", ha="center"); ax.tick_params(axis="x", labelsize=7.5)
hb(fig.add_subplot(g_[1:, 0]), cat.head(10)[::-1], "Top 10 categories, R$ million"); hb(fig.add_subplot(g_[1:, 1]), st.head(10)[::-1], "Top 10 customer states, % of revenue", "{:.1f}%"); fig.savefig(CH / "page1_sales.png", dpi=110); plt.close(fig)

first = o.groupby("CustomerKey").PurchaseDate.transform("min"); newr = o[full].assign(New=(o.PurchaseDate == first)).groupby("YM").New.agg(lambda s: (~s).sum())
fig, g_ = page("2. Customers and payments", [("Repeat customers", f"{R['repeat_rate']}%", "97% bought only once"), ("Paid by credit card", f"{R['payment_records']['credit_card']}%", "of payment records"), ("Card installments", f"{R['card_installments']}", "average"), ("Cancelled or unavailable", f"{R['cancel_pct']}%", "of orders")], (2, 2), .1, .25)
hb(fig.add_subplot(g_[0, 0]), (o.PaymentType.value_counts(normalize=True) * 100).head(4)[::-1], "Main payment type, % of orders", "{:.1f}%"); i_ = o[o.PaymentType == "credit card"].Installments.clip(upper=10).value_counts(normalize=True).sort_index() * 100; i_ = i_[i_.index >= 1]; i_.index = [str(int(k)) if k < 10 else "10+" for k in i_.index]; vb(fig.add_subplot(g_[0, 1]), i_, "Card installments, % of card orders", "{:.0f}%")
newr.index = lab; vb(fig.add_subplot(g_[1, 0]), newr, "Orders from returning customers, per month", rot=60); hb(fig.add_subplot(g_[1, 1]), (x.groupby("CustomerCity").Price.sum() / 1e3).nlargest(8)[::-1], "Top cities, R$ thousand", "{:,.0f}"); fig.savefig(CH / "page2_customers.png", dpi=110); plt.close(fig)

big = S[S.Orders >= 300]
fig, g_ = page("3. Delivery and satisfaction", [("Average delivery", f"{R['delivery_mean']} days", f"median {R['delivery_median']}"), ("Late deliveries", f"{R['late_pct']}%", "of delivered orders"), ("Review when late", f"{a.mean():.2f}", f"{R['low_star'][0]}% give 1 or 2 stars"), ("Review when on time", f"{b.mean():.2f}", f"{R['low_star'][1]}% give 1 or 2 stars")], (2, 2), .07, .15)
s_ = S.Days.sort_values(); vb(fig.add_subplot(g_[0, 0]), s_, "Average delivery days by state", "{:.0f}"); l_ = S.Late.reindex(s_.index); vb(fig.add_subplot(g_[0, 1]), l_, "Late % by state, same order: slow is not the same as late", "{:.0f}", ORANGE)
ax = fig.add_subplot(g_[1, 0]); k = np.arange(5)
for off, q, cc, n in [(-.2, b, BLUE, "On time"), (.2, a, ORANGE, "Late")]:
    h = q.round().value_counts(normalize=True).reindex(range(1, 6)).fillna(0) * 100; w = ax.bar(k + off, h, .38, color=cc, label=n); ax.bar_label(w, [f"{v:.0f}%" for v in h], fontsize=8, padding=2)
ax.set_xticks(k, [f"{v} star" for v in range(1, 6)]); ax.set_yticks([]); ax.grid(False); ax.legend(loc="upper center", ncol=2); ax.set_title("Review score, late vs on time"); ax.spines["left"].set_visible(False)
lm = dl[dl.YM.between("2017-01", "2018-08")].groupby("YM").IsLate.mean() * 100; ax = fig.add_subplot(g_[1, 1]); ax.plot(lab, lm, color=ORANGE, lw=2.4, marker="o"); ax.set_ylim(0, lm.max() * 1.2); ax.set_title("Late % by purchase month"); ax.tick_params(axis="x", rotation=60, labelsize=7.5); fig.savefig(CH / "page3_delivery.png", dpi=110); plt.close(fig)
R["late_worst_months"] = {str(k): round(v, 1) for k, v in lm.nlargest(3).items()}

fig, g_ = page("4. Sellers", [("Sellers", f"{len(se):,}", ""), ("Revenue from the top 10%", f"{R['top10pct_sellers']}%", ""), ("Sellers to review", f"{len(risk)}", "over 50 orders and under 3.5 stars"), ("Their revenue", f"R${risk.Revenue.sum()/1e3:,.0f}k", "")], (2, 2), .09, .25)
hb(fig.add_subplot(g_[0, 0]), (sel.Revenue.head(8) / 1e3).rename(se.set_index("SellerKey").Seller)[::-1], "Top sellers, R$ thousand", "{:.0f}"); hb(fig.add_subplot(g_[0, 1]), se.SellerState.value_counts().head(8)[::-1], "Sellers by state", "{:,.0f}")
ax = fig.add_subplot(g_[1, 0]); big_s = sel[sel.Orders > 50]; ax.scatter(big_s.Review, big_s.Revenue / 1e3, color=BLUE, s=18, alpha=.6, edgecolor="white", linewidth=.4); ax.scatter(risk.Review, risk.Revenue / 1e3, color=ORANGE, s=26, edgecolor="white"); ax.axvline(3.5, color=GREY, ls="--"); ax.set(xlabel="Average review", title="Revenue (R$ thousand) and review, sellers with over 50 orders")
ax = fig.add_subplot(g_[1, 1]); ax.plot(np.arange(1, len(sel) + 1) / len(sel) * 100, sel.Revenue.cumsum() / rev * 100, color=BLUE, lw=2.4); ax.scatter([10], [R["top10pct_sellers"]], color=ORANGE, zorder=5); ax.annotate(f"Top 10% = {R['top10pct_sellers']}%", (10, R["top10pct_sellers"]), xytext=(8, -14), textcoords="offset points"); ax.set(xlabel="Sellers, largest first (%)", title="Share of revenue (%)", ylim=(0, 105)); fig.savefig(CH / "page4_sellers.png", dpi=110); plt.close(fig)
json.dump(R, open(OUT / "results.json", "w"), indent=2, default=float); print(R["late_worst_months"])
