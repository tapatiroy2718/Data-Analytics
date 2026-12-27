# E-commerce Orders Dashboard

What 99,441 orders say about sales, customers, delivery and sellers at Olist, a Brazilian online marketplace. It comes as a dashboard for Power BI, Tableau Public and Looker Studio, all using the same data model.

**Tools:** Power BI (DAX, Power Query), Tableau Public, Looker Studio, Python (pandas, SciPy, Matplotlib)  **Data:** [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0), September 2016 to October 2018  **Brief:** [05_Ecommerce_Orders_PowerBI](https://github.com/edusatyaki/DataAnalyticsProjrectIdeas/tree/main/05_Ecommerce_Orders_PowerBI)

![Sales overview](charts/page1_sales.png)

*The page pictures here are previews drawn in Python from the same data model. They are not screenshots of the BI tools.*

## Main results

1. **Revenue is R$13.59M,** with an average order of R$138 and a median of R$87.
2. **Growth has stopped.** January to August revenue was 2.4 times higher in 2018 than in 2017, but within 2018 it went from R$944k a month (January to April) to R$903k (May to August).
3. **Only 3.1% of customers ever came back.**
4. **Late orders score 2.27 stars and on-time orders 4.29.** 62% of late orders get 1 or 2 stars, against 9% of the rest.
5. **Late delivery is not the whole story.** Late orders cause about a third (33%) of 1 and 2 star reviews. Two thirds come from orders that arrived on time, so something else is wrong too.
6. **Slow is not the same as late.** Amazonas and Amapá wait 26 to 27 days, but only 3% of orders are late, because the promised dates already allow for it. The worst states for lateness are in the North-East: Alagoas (21%), Maranhão (17%) and Sergipe (15%).
7. **The top 10% of sellers earn 67.5% of revenue.**

![Delivery and satisfaction](charts/page3_delivery.png)

## Open the dashboard

| Tool | File | How |
|---|---|---|
| **Power BI** | [`powerbi/Ecommerce_Dashboard.pbip`](powerbi/) | Download the repository, open the file in Power BI Desktop and press **Refresh**. It reads the data from this repository. Choose *Anonymous* if asked. Use *Save as* to make a `.pbix` |
| **Tableau Public** | [`tableau/Ecommerce_Dashboard.twbx`](tableau/) | Open in Tableau Public (2026.1 or later). The data is inside the file. Use *Save to Tableau Public* to publish it |
| **Looker Studio** | [`looker_studio/BUILD_GUIDE.md`](looker_studio/BUILD_GUIDE.md) | Looker Studio cannot import a file, so this guide gives the upload, the formulas and each page |

**Pages:** 1 Sales, 2 Customers and payments, 3 Delivery and satisfaction, 4 Sellers.

<details><summary>Show the other two pages</summary>

![Customers and payments](charts/page2_customers.png)
![Sellers](charts/page4_sellers.png)

</details>

## Data model

```
Products ──┐
           ├──< OrderItems >──── Orders >──── Calendar
Sellers ───┘   (price, freight)  (customer, payment, review, delivery)
```

- **One row per order.** Payments and reviews are combined to one row per order first. Joining them directly would count revenue more than once.
- **Real people, not order IDs.** Olist gives every order a new `customer_id`. This model uses `customer_unique_id`, which is why the repeat rate is 3.1% and not zero.
- **Filters work both ways between orders and items,** so choosing a category also filters delivery and review figures.
- **Short numeric keys** replace the original 32-character IDs.

All 24 DAX measures are in [`powerbi/measures.dax`](powerbi/measures.dax).

## Checks and tests

- Revenue matches the raw file (R$13.59M), and joins do not multiply rows.
- 99,441 orders, 96,096 customers and 96,470 delivered orders, all as expected.
- The Power BI report passes Microsoft's report validator and file schemas. The Tableau workbook passes Tableau's official schema.

| Question | Test | Result | Answer |
|---|---|---|---|
| Do late orders get the same reviews? | Welch t, Mann-Whitney | 2.27 vs 4.29, d = −1.47, p < 1e-300 | No |
| Is delivery time equal across states? | Kruskal-Wallis | ε² = 0.25, p < 1e-300 | No |

## Recommendations

1. **Fix lateness where it happens:** Alagoas, Maranhão, Sergipe, Piauí and Ceará for the rate, and São Paulo and Rio de Janeiro for the volume (51% of all late orders).
2. **Prepare for peaks.** Late deliveries reached 12% in November 2017 and 19% in March 2018, against an average of 7%.
3. **Read the bad reviews of on-time orders.** They are two thirds of the problem and this data does not explain them.
4. **Start a second-order programme.** With 97% one-time buyers, retention is the largest untapped source of growth.
5. **Look after the top sellers and check 18 weak ones.** These have over 50 orders and average under 3.5 stars ([list](outputs/sellers_to_review.csv)).

## Run the Python part

```bash
pip install -r requirements.txt
python scripts/01_prepare.py   # cleans the data and builds data_model/
python scripts/02_analyse.py   # tests, results and page previews
```

## Limitations

- The data ends in 2018 and covers one marketplace.
- 775 orders have no items (cancelled or unavailable). They count as orders but have no revenue.
- A review belongs to the whole order, so an order with two sellers counts for both.
- The late and on-time comparison shows a strong link, not proof of cause.
- DAX results were checked against Python by logic, not by running both side by side.

**Data:** Olist, CC BY-NC-SA 4.0. The files in `data_model/` are adapted from it and carry the same licence, so they are not for commercial use. The optional geolocation file is not included.
