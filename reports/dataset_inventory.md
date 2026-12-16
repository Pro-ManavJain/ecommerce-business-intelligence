# Dataset inventory — measured from provided CSVs

| File | Rows | Columns | Bytes |
|---|---:|---:|---:|
| `olist_customers_dataset.csv` | 99,441 | 5 | 9,033,957 |
| `olist_geolocation_dataset.csv` | 1,000,163 | 5 | 61,273,883 |
| `olist_order_items_dataset.csv` | 112,650 | 7 | 15,438,671 |
| `olist_order_payments_dataset.csv` | 103,886 | 5 | 5,777,138 |
| `olist_order_reviews_dataset.csv` | 99,224 | 7 | 14,451,670 |
| `olist_orders_dataset.csv` | 99,441 | 8 | 17,654,914 |
| `olist_products_dataset.csv` | 32,951 | 9 | 2,379,446 |
| `olist_sellers_dataset.csv` | 3,095 | 4 | 174,703 |
| `product_category_name_translation.csv` | 71 | 2 | 2,613 |

## Candidate key checks

| File | Candidate key | Rows | Distinct keys | Unique? |
|---|---|---:|---:|---|
| `olist_orders_dataset.csv` | `order_id` | 99,441 | 99,441 | True |
| `olist_customers_dataset.csv` | `customer_id` | 99,441 | 99,441 | True |
| `olist_products_dataset.csv` | `product_id` | 32,951 | 32,951 | True |
| `olist_sellers_dataset.csv` | `seller_id` | 3,095 | 3,095 | True |
| `olist_order_items_dataset.csv` | `(order_id, order_item_id)` | 112,650 | 112,650 | True |
| `olist_order_payments_dataset.csv` | `(order_id, payment_sequential)` | 103,886 | 103,886 | True |
| `olist_order_reviews_dataset.csv` | `(review_id, order_id)` | 99,224 | 99,224 | True |

## Distinct-key relationship coverage

| Relationship | Child distinct values | Matched | Unmatched | Coverage |
|---|---:|---:|---:|---:|
| `orders.customer_id` | 99,441 | 99,441 | 0 | 100.0% |
| `order_items.order_id` | 98,666 | 98,666 | 0 | 100.0% |
| `order_items.product_id` | 32,951 | 32,951 | 0 | 100.0% |
| `order_items.seller_id` | 3,095 | 3,095 | 0 | 100.0% |
| `payments.order_id` | 99,440 | 99,440 | 0 | 100.0% |
| `reviews.order_id` | 98,673 | 98,673 | 0 | 100.0% |
| `products.category` | 73 | 71 | 2 | 97.26% |

Column-level sample types and null counts: `../documentation/data_dictionary.csv`. Types are inferred from up to 1,000 non-null values per column.
