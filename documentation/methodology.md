# Methodology and metric definitions

- Preserve raw CSVs unchanged. Cleaning writes separate copies and does not delete rows or impute values automatically.
- Merchandise revenue in starter analysis = sum of `price` for items belonging to delivered orders; freight is excluded. Payment value is tracked separately.
- AOV = delivered order merchandise value divided by delivered order count.
- Grain must be explicit: order items, payments, and reviews may have multiple rows per order. Aggregate each fact to order grain before combining.
- Customer repeat analysis uses `customer_unique_id`, not order-level `customer_id`.
- Date parsing uses UTC-aware timestamps in Python. Confirm source timezone meaning before interpreting local time.
- All result files are computed from the downloaded source; the code contains no prefilled metrics.
