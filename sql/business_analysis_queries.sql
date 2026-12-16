-- All revenue definitions are explicit. Merchandise value = item price; freight and payment value are separate.
-- 01 Table counts
SELECT 'orders' table_name, count(*) row_count FROM olist.orders UNION ALL SELECT 'items',count(*) FROM olist.order_items;
-- 02 Order status mix
SELECT order_status,count(*) FROM olist.orders GROUP BY 1 ORDER BY 2 DESC;
-- 03 Monthly orders
SELECT date_trunc('month',order_purchase_timestamp) month,count(*) orders FROM olist.orders GROUP BY 1 ORDER BY 1;
-- 04 Delivered merchandise revenue
SELECT sum(i.price) item_revenue FROM olist.order_items i JOIN olist.orders o USING(order_id) WHERE o.order_status='delivered';
-- 05 Monthly merchandise revenue
SELECT date_trunc('month',o.order_purchase_timestamp) month,sum(i.price) revenue FROM olist.orders o JOIN olist.order_items i USING(order_id) WHERE o.order_status='delivered' GROUP BY 1 ORDER BY 1;
-- 06 AOV from item price per delivered order
WITH x AS (SELECT order_id,sum(price) merchandise FROM olist.order_items GROUP BY order_id) SELECT avg(merchandise) FROM x JOIN olist.orders USING(order_id) WHERE order_status='delivered';
-- 07 Freight totals (not revenue)
SELECT sum(i.freight_value) freight_total FROM olist.order_items i JOIN olist.orders o USING(order_id) WHERE o.order_status='delivered';
-- 08 Revenue/category
SELECT coalesce(t.product_category_name_english,p.product_category_name,'(missing)') category,sum(i.price) revenue FROM olist.order_items i JOIN olist.orders o USING(order_id) JOIN olist.products p USING(product_id) LEFT JOIN olist.category_translation t USING(product_category_name) WHERE o.order_status='delivered' GROUP BY 1 ORDER BY 2 DESC;
-- 09 Top products
SELECT i.product_id,sum(i.price) revenue,count(*) item_rows FROM olist.order_items i JOIN olist.orders o USING(order_id) WHERE o.order_status='delivered' GROUP BY 1 ORDER BY 2 DESC LIMIT 20;
-- 10 Seller contribution
SELECT seller_id,sum(price) revenue,count(DISTINCT order_id) orders FROM olist.order_items GROUP BY seller_id ORDER BY revenue DESC;
-- 11 Seller rank
SELECT seller_id,sum(price) revenue,rank() over(order by sum(price) desc) seller_rank FROM olist.order_items GROUP BY seller_id;
-- 12 Orders per customer identity (unique customer key)
SELECT c.customer_unique_id,count(DISTINCT o.order_id) orders FROM olist.customers c JOIN olist.orders o USING(customer_id) GROUP BY 1 ORDER BY 2 DESC;
-- 13 Repeat customer counts
WITH f AS (SELECT c.customer_unique_id,count(DISTINCT o.order_id) n FROM olist.customers c JOIN olist.orders o USING(customer_id) GROUP BY 1) SELECT CASE WHEN n>1 THEN 'repeat' ELSE 'one_order' END segment,count(*) customers FROM f GROUP BY 1;
-- 14 Customer revenue rank, merchandise by customer
WITH c AS (SELECT cu.customer_unique_id,sum(i.price) revenue FROM olist.orders o JOIN olist.customers cu USING(customer_id) JOIN olist.order_items i USING(order_id) WHERE o.order_status='delivered' GROUP BY 1) SELECT *,dense_rank() over(order by revenue desc) FROM c;
-- 15 Payment types; payment fact kept separate from item fact
SELECT payment_type,count(*) payment_rows,sum(payment_value) payment_value FROM olist.order_payments GROUP BY 1 ORDER BY 3 DESC;
-- 16 Installments
SELECT payment_installments,count(*) payment_rows,sum(payment_value) value FROM olist.order_payments GROUP BY 1 ORDER BY 1;
-- 17 Pre-aggregate payments before order join
WITH p AS (SELECT order_id,sum(payment_value) paid FROM olist.order_payments GROUP BY order_id) SELECT o.order_status,count(*) orders,sum(p.paid) paid FROM olist.orders o LEFT JOIN p USING(order_id) GROUP BY 1;
-- 18 Average review score
SELECT avg(review_score),count(*) review_rows FROM olist.order_reviews;
-- 19 Review score distribution
SELECT review_score,count(*) FROM olist.order_reviews GROUP BY 1 ORDER BY 1;
-- 20 Reviews vs delivery lateness (reviews and item data not joined)
WITH d AS (SELECT order_id,order_delivered_customer_date>order_estimated_delivery_date late FROM olist.orders), r AS (SELECT order_id,avg(review_score) score FROM olist.order_reviews GROUP BY order_id) SELECT late,avg(score),count(*) orders FROM d JOIN r USING(order_id) GROUP BY late;
-- 21 Delivery days
SELECT avg(extract(epoch from(order_delivered_customer_date-order_purchase_timestamp))/86400) avg_days FROM olist.orders WHERE order_delivered_customer_date IS NOT NULL;
-- 22 Late rate
SELECT avg((order_delivered_customer_date>order_estimated_delivery_date)::int)*100 late_pct FROM olist.orders WHERE order_delivered_customer_date IS NOT NULL AND order_estimated_delivery_date IS NOT NULL;
-- 23 State order count
SELECT c.customer_state,count(DISTINCT o.order_id) orders FROM olist.orders o JOIN olist.customers c USING(customer_id) GROUP BY 1 ORDER BY 2 DESC;
-- 24 Monthly growth with LAG
WITH m AS (SELECT date_trunc('month',o.order_purchase_timestamp) month,sum(i.price) revenue FROM olist.orders o JOIN olist.order_items i USING(order_id) WHERE o.order_status='delivered' GROUP BY 1) SELECT month,revenue,lag(revenue) over(order by month) prior_month FROM m ORDER BY month;
-- 25 Purchase cohort month and activity month
WITH c AS (SELECT cu.customer_unique_id,min(date_trunc('month',o.order_purchase_timestamp)) cohort FROM olist.orders o JOIN olist.customers cu USING(customer_id) GROUP BY 1), a AS (SELECT DISTINCT cu.customer_unique_id,date_trunc('month',o.order_purchase_timestamp) activity FROM olist.orders o JOIN olist.customers cu USING(customer_id)) SELECT c.cohort,a.activity,count(*) customers FROM c JOIN a USING(customer_unique_id) GROUP BY 1,2 ORDER BY 1,2;
-- 26 Order item count bands
SELECT item_count,count(*) orders FROM (SELECT order_id,count(*) item_count FROM olist.order_items GROUP BY 1) x GROUP BY 1 ORDER BY 1;
-- 27 Estimated delivery lead time by state
SELECT c.customer_state,avg(o.order_estimated_delivery_date-o.order_purchase_timestamp) lead_time FROM olist.orders o JOIN olist.customers c USING(customer_id) GROUP BY 1 ORDER BY 2 DESC;
-- 28 Seller late delivery (attributed item/seller)
WITH s AS (SELECT DISTINCT order_id,seller_id FROM olist.order_items), d AS (SELECT order_id,order_delivered_customer_date>order_estimated_delivery_date late FROM olist.orders) SELECT seller_id,count(*) orders,avg(late::int)*100 late_pct FROM s JOIN d USING(order_id) WHERE late IS NOT NULL GROUP BY 1 HAVING count(*)>=10 ORDER BY late_pct DESC;
-- 29 Payment value reconciliation by order; compare independently, never sum after item join
WITH p AS (SELECT order_id,sum(payment_value) paid FROM olist.order_payments GROUP BY 1), i AS (SELECT order_id,sum(price+freight_value) item_plus_freight FROM olist.order_items GROUP BY 1) SELECT avg(abs(paid-item_plus_freight)) mean_abs_difference FROM p JOIN i USING(order_id);
-- 30 Customer monthly order sequence with ROW_NUMBER
SELECT c.customer_unique_id,o.order_id,o.order_purchase_timestamp,row_number() over(partition by c.customer_unique_id order by o.order_purchase_timestamp) purchase_number FROM olist.orders o JOIN olist.customers c USING(customer_id);
