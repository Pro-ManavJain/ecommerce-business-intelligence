-- Olist business analysis queries for PostgreSQL.
-- Definitions match the Python EDA: delivered orders, item-price merchandise
-- revenue (freight excluded), customer_unique_id for buyer identity.
-- Important: aggregate each one-to-many fact table before joining it to another.
SET TIME ZONE 'UTC';

-- 01. How many rows are loaded at each source-table grain?
SELECT 'orders' table_name, count(*) row_count FROM olist.orders
UNION ALL SELECT 'customers', count(*) FROM olist.customers
UNION ALL SELECT 'order_items', count(*) FROM olist.order_items
UNION ALL SELECT 'payments', count(*) FROM olist.order_payments
UNION ALL SELECT 'reviews', count(*) FROM olist.order_reviews
UNION ALL SELECT 'products', count(*) FROM olist.products
UNION ALL SELECT 'sellers', count(*) FROM olist.sellers
UNION ALL SELECT 'geolocation', count(*) FROM olist.geolocation;

-- 02. What is the order-status mix?
SELECT order_status, count(*) AS orders
FROM olist.orders GROUP BY order_status ORDER BY orders DESC;

-- 03. What is the monthly order volume?
SELECT date_trunc('month', order_purchase_timestamp) AS purchase_month,
       count(*) AS orders
FROM olist.orders
WHERE order_purchase_timestamp IS NOT NULL
GROUP BY 1 ORDER BY 1;

-- 04. What is delivered merchandise value, using item price only?
SELECT sum(i.price) AS merchandise_revenue_brl,
       count(DISTINCT o.order_id) AS delivered_orders
FROM olist.orders o JOIN olist.order_items i USING (order_id)
WHERE o.order_status = 'delivered';

-- 05. What are monthly merchandise revenue, orders, and AOV?
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
)
SELECT date_trunc('month', o.order_purchase_timestamp) AS purchase_month,
       sum(v.merchandise_value) AS merchandise_revenue_brl,
       count(*) AS delivered_orders,
       avg(v.merchandise_value) AS aov_brl
FROM olist.orders o JOIN order_value v USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY 1 ORDER BY 1;

-- 06. What is the overall AOV at the delivered-order grain?
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
)
SELECT avg(v.merchandise_value) AS aov_brl,
       count(*) AS delivered_orders
FROM olist.orders o JOIN order_value v USING (order_id)
WHERE o.order_status = 'delivered';

-- 07. How much freight is charged on delivered items? (Not merchandise revenue.)
SELECT sum(i.freight_value) AS delivered_freight_brl
FROM olist.order_items i JOIN olist.orders o USING (order_id)
WHERE o.order_status = 'delivered';

-- 08. Which product categories contribute most merchandise value?
SELECT coalesce(t.product_category_name_english,
                p.product_category_name, '(missing category)') AS category,
       sum(i.price) AS merchandise_revenue_brl,
       count(*) AS units,
       count(DISTINCT i.product_id) AS products
FROM olist.orders o
JOIN olist.order_items i USING (order_id)
JOIN olist.products p USING (product_id)
LEFT JOIN olist.category_translation t USING (product_category_name)
WHERE o.order_status = 'delivered'
GROUP BY 1 ORDER BY merchandise_revenue_brl DESC;

-- 09. Which products have the highest delivered merchandise value?
SELECT i.product_id, sum(i.price) AS merchandise_revenue_brl,
       count(*) AS units, count(DISTINCT i.order_id) AS orders
FROM olist.order_items i JOIN olist.orders o USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY i.product_id ORDER BY merchandise_revenue_brl DESC LIMIT 20;

-- 10. How do sellers compare on delivered sales, orders, and units?
SELECT i.seller_id, sum(i.price) AS merchandise_revenue_brl,
       count(DISTINCT i.order_id) AS seller_attributed_orders,
       count(*) AS units
FROM olist.order_items i JOIN olist.orders o USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY i.seller_id ORDER BY merchandise_revenue_brl DESC;

-- 11. What are seller ranks by delivered merchandise value?
WITH seller_sales AS (
    SELECT i.seller_id, sum(i.price) AS merchandise_revenue_brl
    FROM olist.order_items i JOIN olist.orders o USING (order_id)
    WHERE o.order_status = 'delivered' GROUP BY i.seller_id
)
SELECT seller_id, merchandise_revenue_brl,
       rank() OVER (ORDER BY merchandise_revenue_brl DESC) AS revenue_rank,
       dense_rank() OVER (ORDER BY merchandise_revenue_brl DESC) AS dense_revenue_rank,
       row_number() OVER (ORDER BY merchandise_revenue_brl DESC, seller_id) AS row_num
FROM seller_sales ORDER BY revenue_rank, seller_id;

-- 12. How many delivered orders has each unique customer placed?
SELECT c.customer_unique_id, count(DISTINCT o.order_id) AS delivered_orders
FROM olist.customers c JOIN olist.orders o USING (customer_id)
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id ORDER BY delivered_orders DESC LIMIT 100;

-- 13. What share of delivered customers are repeat buyers (2+ delivered orders)?
WITH frequency AS (
    SELECT c.customer_unique_id, count(DISTINCT o.order_id) AS delivered_orders
    FROM olist.customers c JOIN olist.orders o USING (customer_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN delivered_orders >= 2 THEN 'repeat' ELSE 'one delivered order' END AS segment,
       count(*) AS customers,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS customer_pct
FROM frequency GROUP BY 1 ORDER BY customers DESC;

-- 14. How are customer sales ranked?
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
), customer_sales AS (
    SELECT c.customer_unique_id, sum(v.merchandise_value) AS merchandise_value
    FROM olist.orders o JOIN olist.customers c USING (customer_id)
    JOIN order_value v USING (order_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT customer_unique_id, merchandise_value,
       dense_rank() OVER (ORDER BY merchandise_value DESC) AS customer_revenue_rank
FROM customer_sales ORDER BY customer_revenue_rank LIMIT 100;

-- 15. Which customers fall into reproducible RFM segments?
-- Recency/monetary quartile cut points preserve tied values; frequency bands
-- match Python: 1, 2, 3-4, and 5+ delivered orders.
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
), customer_rfm AS (
    SELECT c.customer_unique_id,
           count(DISTINCT o.order_id) AS frequency,
           sum(v.merchandise_value) AS monetary,
           extract(epoch FROM (max(max_ts.max_purchase) - max(o.order_purchase_timestamp))) / 86400.0 AS recency_days
    FROM olist.orders o
    JOIN olist.customers c USING (customer_id)
    JOIN order_value v USING (order_id)
    CROSS JOIN (SELECT max(order_purchase_timestamp) AS max_purchase
                FROM olist.orders WHERE order_status = 'delivered') max_ts
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
), cutoffs AS (
    SELECT percentile_cont(0.25) WITHIN GROUP (ORDER BY recency_days) AS r25,
           percentile_cont(0.50) WITHIN GROUP (ORDER BY recency_days) AS r50,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY recency_days) AS r75,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY monetary) AS m25,
           percentile_cont(0.50) WITHIN GROUP (ORDER BY monetary) AS m50,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY monetary) AS m75
    FROM customer_rfm
), scored AS (
    SELECT r.*,
           CASE WHEN recency_days <= r25 THEN 4 WHEN recency_days <= r50 THEN 3
                WHEN recency_days <= r75 THEN 2 ELSE 1 END AS r_score,
           CASE WHEN frequency = 1 THEN 1 WHEN frequency = 2 THEN 2
                WHEN frequency BETWEEN 3 AND 4 THEN 3 ELSE 4 END AS f_score,
           CASE WHEN monetary <= m25 THEN 1 WHEN monetary <= m50 THEN 2
                WHEN monetary <= m75 THEN 3 ELSE 4 END AS m_score
    FROM customer_rfm r CROSS JOIN cutoffs
)
SELECT segment, count(*) AS customers,
       avg(frequency) AS avg_delivered_orders,
       avg(monetary) AS avg_merchandise_value_brl,
       avg(recency_days) AS avg_recency_days
FROM (
    SELECT *,
           CASE WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal / high-frequency'
                WHEN r_score >= 3 AND f_score <= 2 THEN 'Recent / low-frequency'
                WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk / previously frequent'
                ELSE 'Needs reactivation' END AS segment
    FROM scored
) x
GROUP BY segment ORDER BY customers DESC;

-- 16. What are the order sequence numbers for repeat buyers? Uses ROW_NUMBER.
WITH sequenced AS (
    SELECT c.customer_unique_id, o.order_id, o.order_purchase_timestamp,
           row_number() OVER (PARTITION BY c.customer_unique_id
                              ORDER BY o.order_purchase_timestamp, o.order_id) AS purchase_number
    FROM olist.orders o JOIN olist.customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
)
SELECT * FROM sequenced WHERE purchase_number > 1
ORDER BY customer_unique_id, purchase_number LIMIT 100;

-- 17. What payment methods and payment values are observed?
SELECT payment_type, count(*) AS payment_rows,
       count(DISTINCT order_id) AS orders_with_method,
       sum(payment_value) AS payment_value_brl
FROM olist.order_payments GROUP BY payment_type ORDER BY payment_value_brl DESC;

-- 18. What is the installment distribution for credit-card payment rows?
SELECT payment_installments, count(*) AS payment_rows,
       count(DISTINCT order_id) AS orders,
       sum(payment_value) AS payment_value_brl
FROM olist.order_payments WHERE payment_type = 'credit_card'
GROUP BY payment_installments ORDER BY payment_installments;

-- 19. What payment value is recorded by order status? Payment is pre-aggregated.
WITH payment_by_order AS (
    SELECT order_id, sum(payment_value) AS payment_value
    FROM olist.order_payments GROUP BY order_id
)
SELECT o.order_status, count(*) AS orders,
       sum(p.payment_value) AS payment_value_brl
FROM olist.orders o LEFT JOIN payment_by_order p USING (order_id)
GROUP BY o.order_status ORDER BY payment_value_brl DESC NULLS LAST;

-- 20. What is the average review score and review-row count?
SELECT avg(review_score) AS average_review_score,
       count(review_score) AS scored_review_rows
FROM olist.order_reviews;

-- 21. What is the review-score distribution?
SELECT review_score, count(*) AS review_rows
FROM olist.order_reviews WHERE review_score IS NOT NULL
GROUP BY review_score ORDER BY review_score;

-- 22. Is review score associated with lateness? One row per order on each side.
WITH review_by_order AS (
    SELECT order_id, avg(review_score) AS average_review_score
    FROM olist.order_reviews GROUP BY order_id
), delivered_result AS (
    SELECT order_id,
           CASE WHEN order_delivered_customer_date > order_estimated_delivery_date
                THEN 'late' ELSE 'on time / early' END AS delivery_result
    FROM olist.orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
)
SELECT d.delivery_result, avg(r.average_review_score) AS average_review_score,
       count(*) AS reviewed_orders
FROM delivered_result d JOIN review_by_order r USING (order_id)
GROUP BY d.delivery_result ORDER BY d.delivery_result;

-- 23. What is the average valid purchase-to-delivery duration?
SELECT avg(extract(epoch FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400.0) AS mean_delivery_days,
       count(*) AS valid_delivered_orders
FROM olist.orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date >= order_purchase_timestamp;

-- 24. What percentage of valid delivered orders arrived after estimate?
WITH delivered AS (
    SELECT order_id,
           (order_delivered_customer_date > order_estimated_delivery_date)::int AS is_late
    FROM olist.orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
)
SELECT 100.0 * avg(is_late) AS late_delivered_order_pct,
       count(*) AS delivered_orders_with_estimate
FROM delivered;

-- 25. How do delivery results vary by customer state?
SELECT c.customer_state, count(*) AS delivered_orders,
       round(100.0 * avg((o.order_delivered_customer_date > o.order_estimated_delivery_date)::int), 2) AS late_pct,
       avg(extract(epoch FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400.0) AS avg_delivery_days
FROM olist.orders o JOIN olist.customers c USING (customer_id)
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
  AND o.order_delivered_customer_date >= o.order_purchase_timestamp
GROUP BY c.customer_state ORDER BY late_pct DESC;

-- 26. Which states contribute the most delivered merchandise value?
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
)
SELECT c.customer_state, count(*) AS delivered_orders,
       sum(v.merchandise_value) AS merchandise_revenue_brl
FROM olist.orders o JOIN olist.customers c USING (customer_id)
JOIN order_value v USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state ORDER BY merchandise_revenue_brl DESC;

-- 27. What is month-over-month merchandise revenue change?
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp) AS month,
           sum(i.price) AS revenue
    FROM olist.orders o JOIN olist.order_items i USING (order_id)
    WHERE o.order_status = 'delivered'
    GROUP BY 1
), lagged AS (
    SELECT month, revenue, lag(revenue) OVER (ORDER BY month) AS prior_month_revenue
    FROM monthly
)
SELECT month, revenue, prior_month_revenue,
       revenue - prior_month_revenue AS absolute_change,
       100.0 * (revenue - prior_month_revenue) / nullif(prior_month_revenue, 0) AS growth_pct
FROM lagged ORDER BY month;

-- 28. What is customer cohort retention by month since first delivered order?
WITH activity AS (
    SELECT DISTINCT c.customer_unique_id,
           date_trunc('month', o.order_purchase_timestamp)::date AS activity_month
    FROM olist.orders o JOIN olist.customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
), cohort AS (
    SELECT customer_unique_id, min(activity_month) AS cohort_month
    FROM activity GROUP BY customer_unique_id
), cohort_activity AS (
    SELECT c.cohort_month, a.activity_month,
           ((extract(year FROM a.activity_month) - extract(year FROM c.cohort_month)) * 12
             + extract(month FROM a.activity_month) - extract(month FROM c.cohort_month))::int AS cohort_index,
           count(DISTINCT a.customer_unique_id) AS customers
    FROM activity a JOIN cohort c USING (customer_unique_id)
    GROUP BY c.cohort_month, a.activity_month
), cohort_size AS (
    SELECT cohort_month, customers AS cohort_customers
    FROM cohort_activity WHERE cohort_index = 0
)
SELECT a.cohort_month, a.cohort_index, a.customers,
       round(100.0 * a.customers / nullif(s.cohort_customers, 0), 2) AS retention_pct
FROM cohort_activity a JOIN cohort_size s USING (cohort_month)
ORDER BY a.cohort_month, a.cohort_index;

-- 29. What is the item-count distribution per delivered order?
WITH order_items AS (
    SELECT order_id, count(*) AS item_count
    FROM olist.order_items GROUP BY order_id
)
SELECT oi.item_count, count(*) AS delivered_orders
FROM order_items oi JOIN olist.orders o USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY oi.item_count ORDER BY oi.item_count;

-- 30. How does estimated delivery lead time vary by state?
SELECT c.customer_state,
       avg(extract(epoch FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp)) / 86400.0) AS mean_estimated_lead_days,
       count(*) AS orders
FROM olist.orders o JOIN olist.customers c USING (customer_id)
WHERE o.order_status = 'delivered'
  AND o.order_estimated_delivery_date IS NOT NULL
  AND o.order_purchase_timestamp IS NOT NULL
GROUP BY c.customer_state ORDER BY mean_estimated_lead_days DESC;

-- 31. Which sellers have the highest late share on seller-attributed orders?
-- An order with multiple sellers is counted once for each associated seller.
WITH seller_orders AS (
    SELECT DISTINCT order_id, seller_id FROM olist.order_items
), delivery AS (
    SELECT order_id,
           (order_delivered_customer_date > order_estimated_delivery_date)::int AS late
    FROM olist.orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
)
SELECT s.seller_id, count(*) AS seller_attributed_orders,
       100.0 * avg(d.late) AS late_pct
FROM seller_orders s JOIN delivery d USING (order_id)
GROUP BY s.seller_id HAVING count(*) >= 10
ORDER BY late_pct DESC;

-- 32. How do order payment totals reconcile to item price + freight?
-- Pre-aggregate both independent facts to order grain before joining.
WITH payment_by_order AS (
    SELECT order_id, sum(payment_value) AS payment_total
    FROM olist.order_payments GROUP BY order_id
), items_by_order AS (
    SELECT order_id, sum(price + freight_value) AS item_plus_freight
    FROM olist.order_items GROUP BY order_id
)
SELECT count(*) AS comparable_orders,
       avg(abs(p.payment_total - i.item_plus_freight)) AS mean_abs_difference_brl,
       max(abs(p.payment_total - i.item_plus_freight)) AS max_abs_difference_brl
FROM payment_by_order p JOIN items_by_order i USING (order_id);

-- 33. What share of orders have zero-valued payment rows?
SELECT payment_type, count(*) AS zero_payment_rows,
       count(DISTINCT order_id) AS affected_orders
FROM olist.order_payments WHERE payment_value = 0
GROUP BY payment_type ORDER BY zero_payment_rows DESC;

-- 34. Where do category names lack an English translation?
SELECT p.product_category_name,
       count(DISTINCT p.product_id) AS products
FROM olist.products p
LEFT JOIN olist.category_translation t USING (product_category_name)
WHERE p.product_category_name IS NOT NULL
  AND t.product_category_name IS NULL
GROUP BY p.product_category_name ORDER BY products DESC;

-- 35. Which months have the strongest repeat-customer share?
WITH customer_month AS (
    SELECT DISTINCT c.customer_unique_id,
           date_trunc('month', o.order_purchase_timestamp) AS month
    FROM olist.orders o JOIN olist.customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
), monthly_customer_frequency AS (
    SELECT month, customer_unique_id,
           count(*) OVER (PARTITION BY customer_unique_id ORDER BY month
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_active_months
    FROM customer_month
)
SELECT month, count(*) AS active_customers,
       count(*) FILTER (WHERE cumulative_active_months > 1) AS previously_active_customers
FROM monthly_customer_frequency
GROUP BY month ORDER BY month;
