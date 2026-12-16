# Power BI DAX measure handoff

Use these measures with the table and column names described in [powerbi_data_model.md](powerbi_data_model.md). They define the core business measures consistently with the Python and SQL reports. Verify names in Power Query after loading the CSVs.

## Core sales and customer measures

```DAX
Delivered Merchandise Revenue =
CALCULATE(
    SUM(FactOrderItems[price]),
    DimOrder[order_status] = "delivered"
)

Delivered Orders =
CALCULATE(
    DISTINCTCOUNT(DimOrder[order_id]),
    DimOrder[order_status] = "delivered"
)

Average Order Value =
DIVIDE([Delivered Merchandise Revenue], [Delivered Orders])

Delivered Customers =
CALCULATE(
    DISTINCTCOUNT(DimOrder[customer_unique_id]),
    DimOrder[order_status] = "delivered"
)

Payment Value =
SUM(FactPayments[payment_value])
```

Revenue is merchandise item price for delivered orders and excludes freight. Payment value is a separate sum across payment records and must not be presented as merchandise revenue. Do not sum payment and item facts together in a flattened table.

## Delivery measures

```DAX
Late Delivered Orders =
CALCULATE(
    DISTINCTCOUNT(DimOrder[order_id]),
    FILTER(
        DimOrder,
        DimOrder[order_status] = "delivered"
            && NOT ISBLANK(DimOrder[order_delivered_customer_date])
            && NOT ISBLANK(DimOrder[order_estimated_delivery_date])
            && DimOrder[order_delivered_customer_date] > DimOrder[order_estimated_delivery_date]
    )
)

Eligible Delivered Orders for Late Rate =
CALCULATE(
    DISTINCTCOUNT(DimOrder[order_id]),
    FILTER(
        DimOrder,
        DimOrder[order_status] = "delivered"
            && NOT ISBLANK(DimOrder[order_delivered_customer_date])
            && NOT ISBLANK(DimOrder[order_estimated_delivery_date])
    )
)

Late Delivery Rate =
DIVIDE([Late Delivered Orders], [Eligible Delivered Orders for Late Rate])

Average Delivery Days =
AVERAGEX(
    FILTER(
        DimOrder,
        DimOrder[order_status] = "delivered"
            && NOT ISBLANK(DimOrder[order_purchase_timestamp])
            && NOT ISBLANK(DimOrder[order_delivered_customer_date])
            && DimOrder[order_delivered_customer_date] >= DimOrder[order_purchase_timestamp]
    ),
    DATEDIFF(DimOrder[order_purchase_timestamp], DimOrder[order_delivered_customer_date], DAY)
)
```

The late rate denominator excludes delivered orders missing either delivery or estimate timestamp. This makes the eligible population explicit. Average delivery days excludes missing dates and negative intervals.

## Reviews

```DAX
Reviewed Orders =
DISTINCTCOUNT(FactReviewsByOrder[order_id])

Average Order Review =
AVERAGE(FactReviewsByOrder[average_review_score])

Low Review Orders =
CALCULATE(
    DISTINCTCOUNT(FactReviewsByOrder[order_id]),
    FactReviewsByOrder[average_review_score] <= 2
)

Low Review Share =
DIVIDE([Low Review Orders], [Reviewed Orders])
```

`FactReviewsByOrder` must contain at most one row per order, with review scores averaged within order. This avoids counting an order multiple times when the source has more than one review row.

## Repeat customer indicator

This measure counts delivered customers with at least two delivered orders in the current filter context. For a stable lifetime segment, use a precomputed customer summary from Python rather than allowing date slicers to redefine the segment unexpectedly.

```DAX
Repeat Delivered Customers =
COUNTROWS(
    FILTER(
        VALUES(DimOrder[customer_unique_id]),
        CALCULATE([Delivered Orders]) >= 2
    )
)

Repeat Customer Share =
DIVIDE([Repeat Delivered Customers], [Delivered Customers])
```

## Display and validation

- Format revenue, AOV, payment value as BRL currency; rates and shares as percentages; delivery days as one decimal; review score as one decimal.
- Validate headline values against `reports/sql_python_reconciliation.md` and `reports/business_insight_metrics.json` using the same date and status filters.
- Product and seller visuals should use `FactOrderItems`; customer and order delivery visuals should use `DimOrder`. Keep filters single-direction from dimensions to facts. Avoid direct relationships between fact tables.
- The DAX examples are implementation guidance; a native PBIX is not included because Power BI Desktop is unavailable in this Mac environment.
