# Data cleaning and validation log

Raw files were not changed. Cleaned copies are in `data/processed/`.

| File | Rows before | Rows after | Exact duplicates flagged | Rows removed |
|---|---:|---:|---:|---:|
| `olist_customers_dataset.csv` | 99,441 | 99,441 | 0 | 0 |
| `olist_geolocation_dataset.csv` | 1,000,163 | 738,332 | 261,831 | 261,831 |
| `olist_order_items_dataset.csv` | 112,650 | 112,650 | 0 | 0 |
| `olist_order_payments_dataset.csv` | 103,886 | 103,886 | 0 | 0 |
| `olist_order_reviews_dataset.csv` | 99,224 | 99,224 | 0 | 0 |
| `olist_orders_dataset.csv` | 99,441 | 99,441 | 0 | 0 |
| `olist_products_dataset.csv` | 32,951 | 32,951 | 0 | 0 |
| `olist_sellers_dataset.csv` | 3,095 | 3,095 | 0 | 0 |
| `product_category_name_translation.csv` | 71 | 71 | 0 | 0 |

## Cleaning decisions

- Postal prefixes are five-character text values, preserving leading zeros.
- Exact duplicate full rows were removed only from the processed geolocation copy. Distinct coordinates per prefix remain.
- Known timestamps are parsed as UTC. Source missing values remain missing; parse failures are reported by column in the JSON report.
- Other records were not deleted or imputed.
