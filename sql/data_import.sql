-- Run from psql after tables are created. Replace paths for your machine.
-- Prefer client-side \copy, which reads files from the machine running psql.
\copy olist.customers FROM 'data/processed/olist_customers_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.sellers FROM 'data/processed/olist_sellers_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.products FROM 'data/processed/olist_products_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.orders FROM 'data/processed/olist_orders_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.order_items FROM 'data/processed/olist_order_items_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.order_payments FROM 'data/processed/olist_order_payments_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.order_reviews FROM 'data/processed/olist_order_reviews_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.geolocation FROM 'data/processed/olist_geolocation_dataset.csv' WITH (FORMAT csv, HEADER true);
\copy olist.category_translation FROM 'data/processed/product_category_name_translation.csv' WITH (FORMAT csv, HEADER true);
-- CSV column order and date parsing must be checked against the downloaded headers first.
