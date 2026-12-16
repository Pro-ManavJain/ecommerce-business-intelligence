# PostgreSQL and Python reconciliation

The 35-query business analysis script executed successfully with `ON_ERROR_STOP=1`.
The checks compare key PostgreSQL query outputs with `reports/analysis/eda_metrics.json`.
Merchandise value is item price for delivered orders; freight is excluded. Review and payment totals are separate measures.

**Result: PASS** — 9/9 headline measures matched within tolerance; RFM counts matched; imported table counts matched.

| Measure | Python | PostgreSQL | Absolute difference | Tolerance | Status |
|---|---:|---:|---:|---:|---|
| `merchandise_revenue_brl` | 13,221,498.110000 | 13,221,498.110000 | 0.00000000 | 0.01 | PASS |
| `delivered_orders` | 96,478.000000 | 96,478.000000 | 0.00000000 | 0 | PASS |
| `average_order_value_brl` | 137.041586 | 137.041586 | 0.00000000 | 1e-06 | PASS |
| `unique_delivered_customers` | 93,358.000000 | 93,358.000000 | 0.00000000 | 0 | PASS |
| `repeat_delivered_customers` | 2,801.000000 | 2,801.000000 | 0.00000000 | 0 | PASS |
| `mean_valid_purchase_to_delivery_days` | 12.558217 | 12.558217 | 0.00000000 | 1e-06 | PASS |
| `late_rate_among_delivered_pct` | 8.112367 | 8.112367 | 0.00000000 | 1e-06 | PASS |
| `average_review_score` | 4.086421 | 4.086421 | 0.00000000 | 1e-06 | PASS |
| `payment_value_brl` | 16,008,872.120000 | 16,008,872.120000 | 0.00000000 | 0.01 | PASS |

## RFM segment count comparison

| Segment | Python | PostgreSQL | Status |
|---|---:|---:|---|
| At risk / previously frequent | 86 | 86 | PASS |
| Loyal / high-frequency | 142 | 142 | PASS |
| Needs reactivation | 46,593 | 46,593 | PASS |
| Recent / low-frequency | 46,537 | 46,537 | PASS |

## Imported table row counts

| Table | Expected processed rows | PostgreSQL rows | Status |
|---|---:|---:|---|
| `category_translation` | 71 | 71 | PASS |
| `customers` | 99,441 | 99,441 | PASS |
| `geolocation` | 738,332 | 738,332 | PASS |
| `order_items` | 112,650 | 112,650 | PASS |
| `order_payments` | 103,886 | 103,886 | PASS |
| `order_reviews` | 99,224 | 99,224 | PASS |
| `orders` | 99,441 | 99,441 | PASS |
| `products` | 32,951 | 32,951 | PASS |
| `sellers` | 3,095 | 3,095 | PASS |

This validates headline arithmetic across tools. It does not validate every chart or query interpretation; see `documentation/sql_query_guide.md` for query-level definitions and caveats.
