"""Clean the Olist tables into a star schema and build one flat table for Tableau and Looker Studio.

Run from the repository folder: python scripts/01_prepare.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data_model"
OUT.mkdir(exist_ok=True)
read = lambda n, **k: pd.read_csv(ROOT / "data" / f"olist_{n}_dataset.csv", **k)

o = read("orders", parse_dates=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
items, pay, rev, cust, prod, sell = (read(n) for n in ["order_items", "order_payments", "order_reviews", "customers", "products", "sellers"])
tr = pd.read_csv(ROOT / "data" / "product_category_name_translation.csv")

# short whole-number keys: smaller files and faster models than 32-character ids
o = o.sort_values(["order_purchase_timestamp", "order_id"]).reset_index(drop=True)
o["OrderKey"] = o.index + 1
key = lambda s: pd.Series(range(1, s.nunique() + 1), index=sorted(s.unique()))
pk, sk, ck = key(prod.product_id), key(sell.seller_id), key(cust.customer_unique_id)

# ---- products: English category, 610 products without one become "unknown" ----
prod = prod.merge(tr, how="left")
prod["Category"] = prod.product_category_name_english.fillna(prod.product_category_name).fillna("unknown").str.replace("_", " ")
print("products without a category:", prod.product_category_name.isna().sum(), "| without a translation:", (prod.product_category_name.notna() & prod.product_category_name_english.isna()).sum())
products = pd.DataFrame({"ProductKey": prod.product_id.map(pk), "Category": prod.Category}).sort_values("ProductKey")
sellers = pd.DataFrame({"SellerKey": sell.seller_id.map(sk), "SellerState": sell.seller_state, "SellerCity": sell.seller_city.str.title()}).sort_values("SellerKey")
sellers["Seller"] = "Seller " + sellers.SellerKey.astype(str).str.zfill(4)

# ---- orders: one row each, with customer, payment and review folded in so nothing fans out ----
p = pay.sort_values(["order_id", "payment_sequential"]).groupby("order_id").agg(PaymentType=("payment_type", "first"), Installments=("payment_installments", "max"), PaymentValue=("payment_value", "sum"))
r = rev.groupby("order_id").review_score.mean().rename("ReviewScore")
d = o.merge(cust, on="customer_id", validate="1:1").merge(p, on="order_id", how="left").merge(r, on="order_id", how="left")
done = (d.order_status == "delivered") & d.order_delivered_customer_date.notna()
orders = pd.DataFrame({
    "OrderKey": d.OrderKey, "PurchaseDate": d.order_purchase_timestamp.dt.strftime("%Y-%m-%d"), "Status": d.order_status, "CustomerKey": d.customer_unique_id.map(ck),
    "CustomerState": d.customer_state, "CustomerCity": d.customer_city.str.title(), "PaymentType": d.PaymentType.fillna("not recorded").str.replace("_", " "),
    "Installments": d.Installments.astype("Int64"), "PaymentValue": d.PaymentValue.round(2), "ReviewScore": d.ReviewScore.round(2),
    "IsDelivered": done.astype(int), "DeliveryDays": (d.order_delivered_customer_date - d.order_purchase_timestamp).dt.days.where(done).astype("Int64"),
    "IsLate": (done & (d.order_delivered_customer_date.dt.normalize() > d.order_estimated_delivery_date)).astype(int)})
orders["DeliveryStatus"] = orders.IsLate.map({1: "Late", 0: "On time"}).where(done, "Not delivered")
n = orders.groupby("CustomerKey").OrderKey.transform("size")
orders["CustomerType"] = n.gt(1).map({True: "Repeat", False: "One-time"})

it = pd.DataFrame({"OrderKey": items.order_id.map(o.set_index("order_id").OrderKey), "ItemNo": items.order_item_id, "ProductKey": items.product_id.map(pk),
                   "SellerKey": items.seller_id.map(sk), "Price": items.price, "Freight": items.freight_value}).sort_values(["OrderKey", "ItemNo"])
cal = pd.DataFrame({"Date": pd.date_range("2016-09-01", "2018-10-31")})
cal["Year"], cal["MonthNo"], cal["Month"] = cal.Date.dt.year, cal.Date.dt.month, cal.Date.dt.strftime("%b")
cal["YearMonth"], cal["YearMonthNo"] = cal.Date.dt.strftime("%b %Y"), cal.Year * 100 + cal.MonthNo
cal["FullMonth"] = cal.YearMonthNo.between(201701, 201808).map({True: "Yes", False: "No"})  # edge months have only a handful of orders

for name, t in {"OrderItems": it, "Orders": orders, "Products": products, "Sellers": sellers, "Calendar": cal}.items():
    t.to_csv(OUT / f"{name}.csv", index=False)

# ---- flat table: one row per item, plus one row for each order that has no items ----
f = orders.merge(it, on="OrderKey", how="left").merge(products, on="ProductKey", how="left").merge(sellers[["SellerKey", "Seller", "SellerState"]], on="SellerKey", how="left")
f["Category"], f["Seller"], f["SellerState"] = f.Category.fillna("no items"), f.Seller.fillna("no items"), f.SellerState.fillna("no items")
f["FullMonth"] = f.PurchaseDate.str[:7].between("2017-01", "2018-08").map({True: "Yes", False: "No"})
first = ~f.duplicated("OrderKey")  # order-level values repeat on every item, so keep them once for simple averages and sums
for c in ["ReviewScore", "DeliveryDays", "IsDelivered", "IsLate"]:
    f[c + "Once"] = f[c].where(first)
f["OrderOnce"] = first.astype(int)
cols = ["OrderKey", "OrderOnce", "PurchaseDate", "FullMonth", "Status", "CustomerKey", "CustomerType", "CustomerState", "CustomerCity", "PaymentType", "Installments", "DeliveryStatus", "IsDelivered", "IsDeliveredOnce",
        "IsLate", "IsLateOnce", "DeliveryDays", "DeliveryDaysOnce", "ReviewScore", "ReviewScoreOnce", "Category", "Seller", "SellerState", "Price", "Freight"]
for c in ["IsDeliveredOnce", "IsLateOnce", "DeliveryDaysOnce"]:
    f[c] = f[c].astype("Int64")
f[cols].to_csv(OUT / "orders_flat.csv", index=False)
print(f"items {len(it):,} | orders {len(orders):,} | flat {len(f):,} | orders without items {f.Price.isna().sum()}")
