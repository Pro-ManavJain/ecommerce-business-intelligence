-- Run with psql from the project root, after sql/schema.sql, against an EMPTY schema.
-- Example: psql -d olist_analytics -v ON_ERROR_STOP=1 -f sql/data_import.sql
-- \copy reads files on the computer running psql; paths below are repo-relative.
\set ON_ERROR_STOP on

\copy olist.customers (customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state) FROM 'data/processed/olist_customers_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state) FROM 'data/processed/olist_sellers_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.products (product_id, product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm) FROM 'data/processed/olist_products_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.category_translation (product_category_name, product_category_name_english) FROM 'data/processed/product_category_name_translation.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.orders (order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date) FROM 'data/processed/olist_orders_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value) FROM 'data/processed/olist_order_items_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value) FROM 'data/processed/olist_order_payments_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.order_reviews (review_id, order_id, review_score, review_comment_title, review_comment_message, review_creation_date, review_answer_timestamp) FROM 'data/processed/olist_order_reviews_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy olist.geolocation (geolocation_zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state) FROM 'data/processed/olist_geolocation_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')

-- Post-load counts and referential integrity should be compared to the measured
-- inventory in reports/dataset_inventory.md and reports/validation_report.md.
