-- Relational staging schema. Import source CSVs using matching column names and text-safe date parsing.
CREATE SCHEMA IF NOT EXISTS olist;
CREATE TABLE IF NOT EXISTS olist.customers (customer_id text PRIMARY KEY, customer_unique_id text, customer_zip_code_prefix integer, customer_city text, customer_state char(2));
CREATE TABLE IF NOT EXISTS olist.sellers (seller_id text PRIMARY KEY, seller_zip_code_prefix integer, seller_city text, seller_state char(2));
CREATE TABLE IF NOT EXISTS olist.products (product_id text PRIMARY KEY, product_category_name text, product_name_length integer, product_description_length integer, product_photos_qty integer, product_weight_g numeric, product_length_cm numeric, product_height_cm numeric, product_width_cm numeric);
CREATE TABLE IF NOT EXISTS olist.orders (order_id text PRIMARY KEY, customer_id text REFERENCES olist.customers(customer_id), order_status text, order_purchase_timestamp timestamp, order_approved_at timestamp, order_delivered_carrier_date timestamp, order_delivered_customer_date timestamp, order_estimated_delivery_date timestamp);
CREATE TABLE IF NOT EXISTS olist.order_items (order_id text REFERENCES olist.orders(order_id), order_item_id integer, product_id text REFERENCES olist.products(product_id), seller_id text REFERENCES olist.sellers(seller_id), shipping_limit_date timestamp, price numeric, freight_value numeric, PRIMARY KEY(order_id,order_item_id));
CREATE TABLE IF NOT EXISTS olist.order_payments (order_id text REFERENCES olist.orders(order_id), payment_sequential integer, payment_type text, payment_installments integer, payment_value numeric, PRIMARY KEY(order_id,payment_sequential));
CREATE TABLE IF NOT EXISTS olist.order_reviews (review_id text, order_id text REFERENCES olist.orders(order_id), review_score integer, review_comment_title text, review_comment_message text, review_creation_date timestamp, review_answer_timestamp timestamp);
CREATE TABLE IF NOT EXISTS olist.geolocation (geolocation_zip_code_prefix integer, geolocation_lat numeric, geolocation_lng numeric, geolocation_city text, geolocation_state char(2));
CREATE TABLE IF NOT EXISTS olist.category_translation (product_category_name text PRIMARY KEY, product_category_name_english text);
-- Avoid assuming review_id or postal prefix uniqueness until local profile validates it.
