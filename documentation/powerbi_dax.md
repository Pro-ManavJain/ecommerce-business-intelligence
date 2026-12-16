# Power BI handoff

Load the source/processed CSVs in Power BI Desktop. Model dimensions (Customers, Products, Sellers, Date) one-to-many into order/item/payment/review facts. Keep separate fact tables and avoid fact-to-fact many-to-many joins. Use a Date table related to purchase date; add inactive relationships for delivery/review dates as needed.

Example measures (adapt table/column names after loading):
```DAX
Merchandise Revenue = SUM(OrderItems[price])
Freight = SUM(OrderItems[freight_value])
Delivered Orders = CALCULATE(DISTINCTCOUNT(Orders[order_id]), Orders[order_status] = "delivered")
AOV = DIVIDE([Merchandise Revenue], [Delivered Orders])
Customers = DISTINCTCOUNT(Customers[customer_unique_id])
Average Review = AVERAGE(OrderReviews[review_score])
Late Delivered Orders = CALCULATE(DISTINCTCOUNT(Orders[order_id]), FILTER(Orders, NOT ISBLANK(Orders[order_delivered_customer_date]) && Orders[order_delivered_customer_date] > Orders[order_estimated_delivery_date]))
Late Rate = DIVIDE([Late Delivered Orders], [Delivered Orders])
```

The PBIX is a native Power BI Desktop artifact and must be saved from Power BI Desktop after local data/model review. This package provides the model guidance and measures, not a fabricated PBIX.
