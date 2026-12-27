# Build it in Looker Studio

Looker Studio has no file to import, so this guide rebuilds the four pages from one ready-made file.

## 1. Add the data

1. Go to [lookerstudio.google.com](https://lookerstudio.google.com) and choose **Create → Data source → File Upload**.
2. Upload [`data_model/orders_flat.csv`](../data_model/orders_flat.csv) (16 MB, one row per item).
3. Set `PurchaseDate` to *Date*, and `OrderKey` and `CustomerKey` to *Text*.

**Why some columns end in "Once":** an order with three items has three rows, so its review would count three times in a plain average. The `Once` columns hold the value on the first row only.

## 2. Add these fields

| Field | Formula | Type |
|---|---|---|
| Revenue | `SUM(Price)` | Currency (BRL) |
| Orders | `COUNT_DISTINCT(OrderKey)` | Number |
| Average order | `SUM(Price) / COUNT_DISTINCT(CASE WHEN Price IS NOT NULL THEN OrderKey ELSE NULL END)` | Currency (BRL) |
| Customers | `COUNT_DISTINCT(CustomerKey)` | Number |
| Repeat rate | `COUNT_DISTINCT(CASE WHEN CustomerType = "Repeat" THEN CustomerKey ELSE NULL END) / COUNT_DISTINCT(CustomerKey)` | Percent |
| Cancelled % | `COUNT_DISTINCT(CASE WHEN Status IN ("canceled", "unavailable") THEN OrderKey ELSE NULL END) / COUNT_DISTINCT(OrderKey)` | Percent |
| Delivery days | `AVG(DeliveryDaysOnce)` | Number |
| Late % | `SUM(IsLateOnce) / SUM(IsDeliveredOnce)` | Percent |
| Average review | `AVG(ReviewScoreOnce)` | Number |

`Once` fields are correct for the whole report and for filters on state, date and payment type. With a filter on category or seller, they use only orders whose first item matches.

## 3. Build the pages

Add drop-down controls for `CustomerState`, `Category` and `PaymentType` to every page.

| Page | Charts |
|---|---|
| **Sales** | Scorecards: Revenue, Orders, Average order, Customers. Time series by `PurchaseDate` (month): Revenue, and a second one for Orders. Bars: Revenue by `Category` and by `CustomerState` (top 10) |
| **Customers and payments** | Scorecards: Customers, Repeat rate, Cancelled %. Bars: Orders by `PaymentType`. Columns: Orders by `Installments` (filter: credit card). Table by `CustomerCity`: Orders, Revenue, Repeat rate |
| **Delivery and satisfaction** | Scorecards: Delivery days, Late %, Average review. Columns by `CustomerState`: Delivery days, and a second one for Late %. Bars: Average review by `DeliveryStatus`. Time series: Late % |
| **Sellers** | Bars: Revenue by `Seller` (top 15) and by `SellerState`. Scatter: `Seller`, with Average review and Revenue |

For the time series, add the filter `FullMonth = Yes`. The first and last months have only a handful of orders.

## 4. Check it

| Scorecard | Should show |
|---|---|
| Revenue | R$13,591,644 |
| Orders | 99,441 |
| Average order | R$138 |
| Customers | 96,096 |
| Repeat rate | 3.1% |
| Late % | 6.8% |
| Delivery days | 12.1 |

Credit on every page: *Data: Olist Brazilian E-Commerce, CC BY-NC-SA 4.0*
