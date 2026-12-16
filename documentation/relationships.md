# Olist table relationships — validated against supplied CSVs

## Table grain and candidate keys

| Table | Grain | Candidate key validated | Rows |
|---|---|---|---:|
| Orders | One row per order | `order_id` | 99,441 |
| Customers | One row per order-level customer record | `customer_id` | 99,441 |
| Order items | One row per order line | (`order_id`, `order_item_id`) | 112,650 |
| Payments | One row per payment sequence in an order | (`order_id`, `payment_sequential`) | 103,886 |
| Reviews | One row per review/order record | (`review_id`, `order_id`) | 99,224 |
| Products | One row per product | `product_id` | 32,951 |
| Sellers | One row per seller | `seller_id` | 3,095 |
| Geolocation | One row per postal-prefix location record | No unique key assumed | 1,000,163 |
| Category translation | One row per Portuguese category name | `product_category_name` in observed file | 71 |

The simple `order_id` is repeated in item, payment and review tables by design. Avoid treating it as a unique row key there. The source has more than one review record for some IDs, so the local profile validates the composite (`review_id`, `order_id`) as the record key.

## Relationship coverage

The profile checked distinct child values against parent key sets. All observed order-to-customer, item-to-order/product/seller, payment-to-order, and review-to-order values matched a parent key (100% coverage). Product categories have two non-null names without translations: `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`. Blank product categories are separately present.

Postal-code prefixes are not treated as primary or foreign keys: geolocation contains over one million rows and prefixes can repeat. Join only after deciding how to aggregate its multiple coordinates.

See `../reports/dataset_profile.json` for exact measured counts.
