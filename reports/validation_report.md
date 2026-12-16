# Phase 2 data validation report

Checks run against the supplied raw data and current processed copies. `REVIEW` means investigate the observed condition; it does not mean a row was deleted.

**Summary:** 40 passed, 3 need review, 0 failed, out of 43 checks.

## Validation checks

| Status | Check | Observed | Details |
|---|---|---|---|
| PASS | Row count preserved: olist_customers_dataset.csv | `{"raw": 99441, "processed": 99441}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_geolocation_dataset.csv | `{"raw": 1000163, "processed": 738332}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_order_items_dataset.csv | `{"raw": 112650, "processed": 112650}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_order_payments_dataset.csv | `{"raw": 103886, "processed": 103886}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_order_reviews_dataset.csv | `{"raw": 99224, "processed": 99224}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_orders_dataset.csv | `{"raw": 99441, "processed": 99441}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_products_dataset.csv | `{"raw": 32951, "processed": 32951}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: olist_sellers_dataset.csv | `{"raw": 3095, "processed": 3095}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Row count preserved: product_category_name_translation.csv | `{"raw": 71, "processed": 71}` | Only exact duplicate geolocation rows may be removed from the processed copy. |
| PASS | Candidate key unique: olist_orders_dataset.csv (order_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_customers_dataset.csv (customer_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_products_dataset.csv (product_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_sellers_dataset.csv (seller_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_order_items_dataset.csv (order_id, order_item_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_order_payments_dataset.csv (order_id, payment_sequential) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: olist_order_reviews_dataset.csv (review_id, order_id) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Candidate key unique: product_category_name_translation.csv (product_category_name) | `{"duplicate_rows": 0}` | A key is evaluated at the table grain; item, payment, and review tables use composite keys. |
| PASS | Foreign-key coverage: orders.customer_id | `{"distinct_child_keys": 99441, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Foreign-key coverage: order_items.order_id | `{"distinct_child_keys": 98666, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Foreign-key coverage: order_items.product_id | `{"distinct_child_keys": 32951, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Foreign-key coverage: order_items.seller_id | `{"distinct_child_keys": 3095, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Foreign-key coverage: payments.order_id | `{"distinct_child_keys": 99440, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Foreign-key coverage: reviews.order_id | `{"distinct_child_keys": 98673, "unmatched_keys": 0}` | All distinct child keys should resolve to a parent row. |
| PASS | Order status domain | `[]` | Expected source statuses are delivered, shipped, canceled, unavailable, invoiced, processing, created, and approved. |
| PASS | Payment type domain | `[]` | Unrecognized categories are flagged for review, not silently recoded. |
| PASS | Numeric range: olist_order_items_dataset.csv.price | `{"invalid_non_null_values": 0}` | must be greater than zero |
| PASS | Numeric range: olist_order_items_dataset.csv.freight_value | `{"invalid_non_null_values": 0}` | must be nonnegative |
| PASS | Numeric range: olist_order_payments_dataset.csv.payment_value | `{"invalid_non_null_values": 0}` | must be nonnegative; zero values are reviewed separately |
| PASS | Numeric range: olist_order_payments_dataset.csv.payment_installments | `{"invalid_non_null_values": 0}` | must be nonnegative |
| PASS | Numeric range: olist_order_reviews_dataset.csv.review_score | `{"invalid_non_null_values": 0}` | must be an integer from 1 to 5 |
| PASS | Numeric range: olist_geolocation_dataset.csv.geolocation_lat | `{"invalid_non_null_values": 0}` | must be between -90 and 90 |
| PASS | Numeric range: olist_geolocation_dataset.csv.geolocation_lng | `{"invalid_non_null_values": 0}` | must be between -180 and 180 |
| PASS | Zero-valued payment records classified | `{"zero_value_rows": 9, "payment_type_counts": {"voucher": 6, "not_defined": 3}, "orders_with_other_payment_rows_and_positive_total": 5, "sole_zero_not_defined_cancelled_orders": 3}` | Zero voucher rows occur alongside positive payment rows; three zero not_defined rows are sole payment rows for canceled orders. All are retained; negative payment values remain invalid. |
| PASS | Postal prefix format: olist_customers_dataset.csv.customer_zip_code_prefix | `{"malformed_non_null_values": 0}` | Postal prefixes are identifiers and should remain five-character text, including leading zeros. |
| PASS | Postal prefix format: olist_sellers_dataset.csv.seller_zip_code_prefix | `{"malformed_non_null_values": 0}` | Postal prefixes are identifiers and should remain five-character text, including leading zeros. |
| PASS | Postal prefix format: olist_geolocation_dataset.csv.geolocation_zip_code_prefix | `{"malformed_non_null_values": 0}` | Postal prefixes are identifiers and should remain five-character text, including leading zeros. |
| PASS | Timestamp chronology: approval before purchase | `{"violating_rows": 0}` | Chronology anomalies are reported for investigation and are not changed automatically. |
| REVIEW | Timestamp chronology: carrier handoff before purchase | `{"violating_rows": 166}` | Chronology anomalies are reported for investigation and are not changed automatically. |
| PASS | Timestamp chronology: delivery before purchase | `{"violating_rows": 0}` | Chronology anomalies are reported for investigation and are not changed automatically. |
| REVIEW | Timestamp chronology: customer delivery before carrier handoff | `{"violating_rows": 23}` | Chronology anomalies are reported for investigation and are not changed automatically. |
| PASS | Timestamp chronology: estimated delivery before purchase | `{"violating_rows": 0}` | Chronology anomalies are reported for investigation and are not changed automatically. |
| PASS | Timestamp chronology: review answer before review creation | `{"violating_rows": 0}` | Review event ordering check. |
| REVIEW | Product category translation coverage | `{"untranslated_categories": ["pc_gamer", "portateis_cozinha_e_preparadores_de_alimentos"], "blank_product_categories": 610}` | Untranslated nonblank categories and missing category values are documented separately. |

## Review findings and handling

- Nine payment rows have a zero value: six voucher rows belong to orders with other positive payment rows; three `not_defined` zero rows are sole payments on canceled orders. Zero rows remain in the processed data; no negative payment values were found.
- 166 carrier timestamps precede purchase: 165 are within two hours; one is more than 24 hours earlier (the most extreme is reported in the JSON). Keep these source timestamps flagged and exclude invalid intervals from carrier-time metrics; do not shift timestamps without evidence of the source timezone.
- 23 customer-delivery timestamps precede carrier handoff, all from 2016–2017. Keep the order and timestamps; exclude these invalid intervals from carrier-to-customer duration calculations. Delivery-versus-estimate can still use the customer-delivery timestamp.
- 610 products have blank category names; two other nonblank category names lack translations. Preserve the original values and label missing/untranslated categories explicitly in reports.

## Missing values by source table

| File | Column missing counts |
|---|---|
| `olist_customers_dataset.csv` | None |
| `olist_geolocation_dataset.csv` | None |
| `olist_order_items_dataset.csv` | None |
| `olist_order_payments_dataset.csv` | None |
| `olist_order_reviews_dataset.csv` | `review_comment_title`: 87,656, `review_comment_message`: 58,247 |
| `olist_orders_dataset.csv` | `order_approved_at`: 160, `order_delivered_carrier_date`: 1,783, `order_delivered_customer_date`: 2,965 |
| `olist_products_dataset.csv` | `product_category_name`: 610, `product_name_lenght`: 610, `product_description_lenght`: 610, `product_photos_qty`: 610, `product_weight_g`: 2, `product_length_cm`: 2, `product_height_cm`: 2, `product_width_cm`: 2 |
| `olist_sellers_dataset.csv` | None |
| `product_category_name_translation.csv` | None |

Missing review comments and order event timestamps are retained as missing; interpretation depends on the field and order lifecycle. See `data_quality_report.md` for the cleaning actions.
