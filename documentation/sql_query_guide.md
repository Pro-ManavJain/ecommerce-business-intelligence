# PostgreSQL analysis guide

## Business definitions and safe grain

- Merchandise revenue is `SUM(order_items.price)` for `orders.order_status = 'delivered'`. It excludes freight and is not profit.
- AOV is the mean of one merchandise total per delivered order.
- Payments and reviews are separate facts. Aggregate each to `order_id` before joining them to another one-to-many fact.
- Buyers are identified with `customers.customer_unique_id`; `customer_id` is the customer record linked to an order.
- Delivery duration uses delivered orders with non-negative customer-delivery minus purchase intervals. Late means actual customer delivery is after the estimated date.
- RFM uses delivered orders. R and M use percentile-continuous quartile cut points; F uses explicit order-count bands: 1, 2, 3–4, and 5+.
- The SQL script sets the session timezone to UTC so month and cohort boundaries match the timestamp convention used by Python.

## Database setup on macOS

If `psql` is not available on a macOS machine, install PostgreSQL using Homebrew:

```bash
brew install postgresql@17
brew services start postgresql@17
"$(brew --prefix postgresql@17)/bin/psql" --version
```

The current Homebrew PostgreSQL 17 formula and PostgreSQL macOS installation options are documented by [Homebrew Formulae](https://formulae.brew.sh/formula/postgresql@17) and the [PostgreSQL project](https://www.postgresql.org/download/macosx/).

Create a fresh local database and load the schema and processed CSVs from the project root:

```bash
cd /Users/manavjain/Documents/ecommerce-business-intelligence
"$(brew --prefix postgresql@17)/bin/createdb" olist_analytics
"$(brew --prefix postgresql@17)/bin/psql" -d olist_analytics -v ON_ERROR_STOP=1 -f sql/schema.sql
"$(brew --prefix postgresql@17)/bin/psql" -d olist_analytics -v ON_ERROR_STOP=1 -f sql/data_import.sql
```

The import file uses client-side `\copy`; therefore run `psql` with the repository root as its current directory. The schema uses foreign keys and is intended for a new, empty database. The import file is not an upsert and should not be run a second time without clearing/recreating the database.

Check imported table counts and then run the query collection:

```bash
"$(brew --prefix postgresql@17)/bin/psql" -d olist_analytics -c "SELECT 'orders' table_name, count(*) FROM olist.orders UNION ALL SELECT 'items', count(*) FROM olist.order_items;"
"$(brew --prefix postgresql@17)/bin/psql" -d olist_analytics -v ON_ERROR_STOP=1 -f sql/business_analysis_queries.sql
```

Expected source counts are recorded in `reports/dataset_inventory.md`. On this project machine, PostgreSQL 17.12 is installed, all nine processed tables are imported, and all 35 queries execute successfully. Run `python reconcile_sql.py` to rerun the query collection and compare the headline measures, RFM segment counts, and imported row counts against Python. The result is recorded in `reports/sql_python_reconciliation.md`.

## Query catalog

The complete SQL is in [`../sql/business_analysis_queries.sql`](../sql/business_analysis_queries.sql). Result descriptions below explain what to inspect; they do not claim unexecuted values.

| # | Business question and logic | Output and business reading |
|---:|---|---|
| 1 | Are source tables loaded at their expected grains? Counts rows by table. | One row per table; compare with inventory and investigate differences before analysis. |
| 2 | What is the order status mix? Groups orders by status. | Status and order count; shows fulfilled and non-fulfilled volume. |
| 3 | How does order volume change by month? Groups purchases by calendar month. | Month and distinct order count; use to identify demand patterns. |
| 4 | What merchandise value and order count come from delivered orders? Joins item facts to order status. | Merchandise total and delivered order count; excludes freight. |
| 5 | How do monthly revenue, delivered orders, and AOV move together? Pre-aggregates item values by order. | Month, merchandise revenue, orders, and mean order value; interpret AOV with order volume. |
| 6 | What is overall delivered-order AOV? Averages one item-price total per order. | AOV and order count; prevents multi-item orders receiving extra weight. |
| 7 | How much freight was charged on delivered items? Sums freight separately. | Freight total; do not combine it with item-price revenue without changing the KPI definition. |
| 8 | Which categories contribute most? Joins items to products and translation lookup. | Category, revenue, units, and product count; missing/untranslated labels remain explicit. |
| 9 | Which products have highest item-price totals? Groups delivered item lines by product. | Product, revenue, units, orders; high value does not imply margin. |
| 10 | How do sellers compare on sales and order coverage? Groups delivered item lines by seller. | Seller revenue, seller-attributed orders, and units; a multi-seller order may count for each seller. |
| 11 | What is each seller’s relative rank? Uses `RANK`, `DENSE_RANK`, and `ROW_NUMBER`. | Rank columns; ties behave differently for each ranking function. |
| 12 | Which buyers have the most delivered orders? Groups by persistent unique customer key. | Top 100 customer keys and delivered order count; local analytical output, not a public customer export. |
| 13 | What is the repeat-buyer share? Counts delivered orders per unique customer and labels 2+ orders. | Customer count and percentage by segment; denominator is delivered customers. |
| 14 | Which buyers rank highest by merchandise value? Aggregates item value to order, then buyer. | Top 100 customer keys, value, and dense rank; this is descriptive value, not CLV. |
| 15 | What are customer RFM segment sizes? Scores recency, frequency bands, and monetary value. | Segment counts and average measures; segmentation is descriptive and not predictive. |
| 16 | What is the order sequence for repeat buyers? Uses `ROW_NUMBER` per unique customer. | Sample purchase sequence; sequence depends on timestamp and order ID for ties. |
| 17 | What payment methods are recorded? Groups payment rows and counts distinct orders. | Payment-row count, orders using method, and payment value; orders can use multiple methods. |
| 18 | How do credit-card installments vary? Groups credit-card rows by installment count. | Payment rows, orders, value; installments describe payment schedule, not units sold. |
| 19 | How does payment value differ by order status? Pre-aggregates payments before joining to orders. | Orders and payment amount by status; avoids multiplying payment values by item rows. |
| 20 | What is the average scored review and count? Aggregates review rows. | Average score and non-null score count; reflects available reviews only. |
| 21 | How are review scores distributed? Counts rows for each score. | Score and review count; use the full distribution, not average alone. |
| 22 | Is lateness associated with average order rating? Aggregates reviews per order before comparing delivery groups. | Average rating and reviewed orders by delivery result; association does not imply causation. |
| 23 | What is valid purchase-to-delivery duration? Filters to delivered orders and non-negative event intervals. | Mean days and valid order count; excludes invalid durations without deleting records. |
| 24 | What share of delivered orders missed the estimate? Compares actual and estimated dates. | Late percentage and eligible order count; denominator requires both timestamps. |
| 25 | How does delivery vary by customer state? Aggregates valid delivered-order outcomes by state. | Delivered orders, late rate, mean duration; compare states with denominator awareness. |
| 26 | Which states contribute most merchandise value? Uses order status and one order-level value. | Delivered order count and item-price total by state. |
| 27 | What is monthly revenue growth? Uses monthly aggregates and `LAG`. | Current, prior, absolute, and percentage change; first month has no prior comparison. |
| 28 | How does customer cohort retention develop? Defines cohort by first delivered month and activity month. | Customers and retention by cohort age; recent cohorts are right-censored. |
| 29 | How many item rows occur per delivered order? Counts items per order first. | Item-count band and order count; helps understand basket size. |
| 30 | How does estimated delivery lead time vary by state? Averages estimate minus purchase. | Mean planned lead time and order count; this is promised time, not actual performance. |
| 31 | Which sellers have a high late share? Deduplicates seller/order pairs before attaching delivery result. | Seller-attributed orders and late percentage for sellers with at least 10 orders; order may be attributed to multiple sellers. |
| 32 | Do payment totals reconcile with item price plus freight? Aggregates both independent facts to order grain. | Comparable orders and absolute differences; investigate differences rather than assuming one fact is wrong. |
| 33 | Which payment rows have zero value? Counts zero rows and affected orders by payment type. | Zero rows and orders; retain source records and interpret with order status/context. |
| 34 | Which product categories lack English translation? Left joins category names to the lookup. | Untranslated category names and product counts; preserve source labels. |
| 35 | Which months include previously active customers? Tracks unique delivered customer-months with a window count. | Active and previously active customers by month; active-month repeat is different from repeat orders. |

## Common interview questions

1. Why can joining items and payments directly inflate revenue? Each order can have multiple rows in both tables, producing a many-to-many multiplication; aggregate each fact to order grain first.
2. Why is item price not necessarily total revenue? It excludes freight and does not account for refunds, taxes, discounts, commissions, or cost.
3. Why use `customer_unique_id`? The source `customer_id` identifies the order-associated customer row; unique ID is used to identify repeat buyers.
4. When is a `LEFT JOIN` preferable to `INNER JOIN`? When retaining parent entities without matching optional child rows, such as orders without a payment record.
5. What does `LAG` do? It reads a value from a preceding row in the specified order, useful for month-over-month comparisons.
6. Why are cohort results near the end of the dataset incomplete? Later first-purchase cohorts have fewer subsequent months observed (right-censoring).
