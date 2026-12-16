-- PostgreSQL relational model for the processed Olist source tables.
-- Run from the repository root. Timestamps are timestamptz because the
-- processed CSVs contain explicit UTC offsets. Postal prefixes are text to
-- preserve leading zeros. This is a source/staging model, not a star schema.

CREATE SCHEMA IF NOT EXISTS olist;

CREATE TABLE IF NOT EXISTS olist.customers (
    customer_id text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    customer_zip_code_prefix char(5),
    customer_city text,
    customer_state char(2)
);

CREATE TABLE IF NOT EXISTS olist.sellers (
    seller_id text PRIMARY KEY,
    seller_zip_code_prefix char(5),
    seller_city text,
    seller_state char(2)
);

CREATE TABLE IF NOT EXISTS olist.products (
    product_id text PRIMARY KEY,
    product_category_name text,
    product_name_lenght numeric,
    product_description_lenght numeric,
    product_photos_qty numeric,
    product_weight_g numeric,
    product_length_cm numeric,
    product_height_cm numeric,
    product_width_cm numeric
);

CREATE TABLE IF NOT EXISTS olist.category_translation (
    product_category_name text PRIMARY KEY,
    product_category_name_english text
);

CREATE TABLE IF NOT EXISTS olist.orders (
    order_id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES olist.customers(customer_id),
    order_status text NOT NULL,
    order_purchase_timestamp timestamptz,
    order_approved_at timestamptz,
    order_delivered_carrier_date timestamptz,
    order_delivered_customer_date timestamptz,
    order_estimated_delivery_date timestamptz
);

CREATE TABLE IF NOT EXISTS olist.order_items (
    order_id text NOT NULL REFERENCES olist.orders(order_id),
    order_item_id integer NOT NULL,
    product_id text NOT NULL REFERENCES olist.products(product_id),
    seller_id text NOT NULL REFERENCES olist.sellers(seller_id),
    shipping_limit_date timestamptz,
    price numeric(12,2) NOT NULL CHECK (price > 0),
    freight_value numeric(12,2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE IF NOT EXISTS olist.order_payments (
    order_id text NOT NULL REFERENCES olist.orders(order_id),
    payment_sequential integer NOT NULL,
    payment_type text NOT NULL,
    payment_installments integer NOT NULL CHECK (payment_installments >= 0),
    payment_value numeric(12,2) NOT NULL CHECK (payment_value >= 0),
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE IF NOT EXISTS olist.order_reviews (
    review_id text NOT NULL,
    order_id text NOT NULL REFERENCES olist.orders(order_id),
    review_score integer CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title text,
    review_comment_message text,
    review_creation_date timestamptz,
    review_answer_timestamp timestamptz,
    PRIMARY KEY (review_id, order_id)
);

-- Geolocation has many coordinates per postal prefix. No postal-prefix PK.
CREATE TABLE IF NOT EXISTS olist.geolocation (
    geolocation_zip_code_prefix char(5) NOT NULL,
    geolocation_lat numeric,
    geolocation_lng numeric,
    geolocation_city text,
    geolocation_state char(2)
);

CREATE INDEX IF NOT EXISTS ix_orders_customer_id ON olist.orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_purchase_ts ON olist.orders(order_purchase_timestamp);
CREATE INDEX IF NOT EXISTS ix_orders_status ON olist.orders(order_status);
CREATE INDEX IF NOT EXISTS ix_items_product_id ON olist.order_items(product_id);
CREATE INDEX IF NOT EXISTS ix_items_seller_id ON olist.order_items(seller_id);
CREATE INDEX IF NOT EXISTS ix_payments_order_id ON olist.order_payments(order_id);
CREATE INDEX IF NOT EXISTS ix_reviews_order_id ON olist.order_reviews(order_id);
