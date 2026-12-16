# Power BI data model blueprint

## Design goal

Keep each table at a clearly defined grain. Orders, items, payments, and reviews are not interchangeable: joining all their raw rows creates fan-out and inflates counts and sums. Use separate fact tables with shared dimensions and one-directional filters.

## Tables and grains

| Table | Grain | Key fields |
|---|---|---|
| `DimOrder` | One row per `order_id` | order ID, customer unique ID, status, purchase/approval/delivery/estimate timestamps, customer state |
| `DimCustomer` | One row per `customer_unique_id` | customer unique ID and any selected customer attributes |
| `DimProduct` | One row per `product_id` | product ID, translated category, dimensions |
| `DimSeller` | One row per `seller_id` | seller ID, city, state |
| `DimDate` | One row per calendar date | date, year, quarter, month, month label |
| `FactOrderItems` | One row per (`order_id`, `order_item_id`) | order ID, item ID, product ID, seller ID, price, freight, shipping limit |
| `FactPayments` | One row per (`order_id`, `payment_sequential`) | order ID, payment type, installments, payment value |
| `FactReviewsByOrder` | One row per `order_id` with at least one review | order ID, average review score, review row count, review timestamps as needed |

## Relationships

- `DimOrder[order_id]` 1 → * `FactOrderItems[order_id]`
- `DimOrder[order_id]` 1 → * `FactPayments[order_id]`
- `DimOrder[order_id]` 1 → 0/1 `FactReviewsByOrder[order_id]`
- `DimProduct[product_id]` 1 → * `FactOrderItems[product_id]`
- `DimSeller[seller_id]` 1 → * `FactOrderItems[seller_id]`
- `DimCustomer[customer_unique_id]` 1 → * `DimOrder[customer_unique_id]`
- `DimDate[Date]` 1 → * `DimOrder[PurchaseDate]` (active)
- Optional date roles for delivery and review date should use inactive relationships and explicit `USERELATIONSHIP` measures, or separate role-playing date tables.

Set cross-filter direction to single from dimensions toward facts. Do not create direct relationships between item, payment, or review facts. Do not join raw review rows directly to order items.

## Power Query preparation

1. Import the original or cleaned CSVs from `data/processed/`.
2. Parse timestamp columns as date/time, then create date-only keys for calendar relationships.
3. Join `product_category_name_translation.csv` to products on `product_category_name`; retain original Portuguese category and translated English label.
4. Aggregate reviews by `order_id` before loading `FactReviewsByOrder`. Keep the mean score and review-row count; do not discard the original source.
5. Create `DimOrder` from one row per order and merge the customer unique key and customer state. Validate order ID uniqueness before loading.
6. Create `DimCustomer` as distinct `customer_unique_id` values. Customer location may vary by order in the source, so do not assume customer-level geography is static unless validated.
7. Create `DimDate` covering the purchase date range and mark it as the model's date table.
8. Keep payments separate. Payment value is recorded tender value, not the delivered merchandise revenue measure.

## Validation before publishing

- Confirm `DimOrder[order_id]` is unique and each dimension key has no duplicates.
- Confirm every item, payment, review, product, seller, and customer key resolves to its parent or is explicitly handled as an unknown member.
- Compare delivered item-price total, delivered order count, AOV, and customer count against `reports/business_insight_metrics.json` and SQL reconciliation outputs.
- Confirm that item totals do not change when a payment or review visual is added to another report page.
- Treat the dataset as historical 2016–2018 observations; report date filters and metric definitions visibly.

The model file and DAX guide provide a reproducible implementation plan. A native `.pbix` still must be built and saved in Power BI Desktop; it is not represented as completed here.
