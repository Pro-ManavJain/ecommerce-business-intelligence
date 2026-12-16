"""Compare key PostgreSQL results with the measured Python EDA outputs."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
METRICS_PATH = ROOT / "reports" / "analysis" / "eda_metrics.json"
SEGMENTS_PATH = ROOT / "reports" / "analysis" / "customer_segments.csv"
REPORT_PATH = ROOT / "reports" / "sql_python_reconciliation.md"
QUALITY_PATH = ROOT / "reports" / "data_quality_report.json"

SQL = r"""
SET TIME ZONE 'UTC';
WITH order_value AS (
    SELECT order_id, sum(price) AS merchandise_value
    FROM olist.order_items GROUP BY order_id
), delivered AS (
    SELECT o.order_id, o.customer_id, o.order_purchase_timestamp,
           o.order_delivered_customer_date, o.order_estimated_delivery_date,
           v.merchandise_value
    FROM olist.orders o JOIN order_value v USING (order_id)
    WHERE o.order_status = 'delivered'
), customer_frequency AS (
    SELECT c.customer_unique_id, count(DISTINCT d.order_id) AS frequency
    FROM delivered d JOIN olist.customers c USING (customer_id)
    GROUP BY c.customer_unique_id
), summary AS (
    SELECT sum(merchandise_value) AS merchandise_revenue_brl,
           count(*) AS delivered_orders,
           avg(merchandise_value) AS average_order_value_brl,
           (SELECT count(*) FROM customer_frequency) AS unique_delivered_customers,
           (SELECT count(*) FROM customer_frequency WHERE frequency >= 2) AS repeat_delivered_customers,
           (SELECT avg(extract(epoch FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400.0)
            FROM delivered
            WHERE order_delivered_customer_date IS NOT NULL
              AND order_purchase_timestamp IS NOT NULL
              AND order_delivered_customer_date >= order_purchase_timestamp) AS mean_valid_purchase_to_delivery_days,
           (SELECT 100.0 * avg((order_delivered_customer_date > order_estimated_delivery_date)::int)
            FROM delivered
            WHERE order_delivered_customer_date IS NOT NULL
              AND order_estimated_delivery_date IS NOT NULL) AS late_rate_among_delivered_pct,
           (SELECT avg(review_score) FROM olist.order_reviews) AS average_review_score,
           (SELECT sum(payment_value) FROM olist.order_payments) AS payment_value_brl
    FROM delivered
)
SELECT json_build_object(
    'merchandise_revenue_brl', merchandise_revenue_brl,
    'delivered_orders', delivered_orders,
    'average_order_value_brl', average_order_value_brl,
    'unique_delivered_customers', unique_delivered_customers,
    'repeat_delivered_customers', repeat_delivered_customers,
    'mean_valid_purchase_to_delivery_days', mean_valid_purchase_to_delivery_days,
    'late_rate_among_delivered_pct', late_rate_among_delivered_pct,
    'average_review_score', average_review_score,
    'payment_value_brl', payment_value_brl
)::text
FROM summary;
"""

RFM_SQL = r"""
SET TIME ZONE 'UTC';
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
), segment_counts AS (
    SELECT CASE WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal / high-frequency'
                WHEN r_score >= 3 AND f_score <= 2 THEN 'Recent / low-frequency'
                WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk / previously frequent'
                ELSE 'Needs reactivation' END AS segment,
           count(*) AS customers
    FROM scored GROUP BY 1
)
SELECT json_object_agg(segment, customers)::text FROM segment_counts;
"""

COUNT_SQL = r"""
SELECT json_object_agg(table_name, row_count)::text
FROM (
    SELECT 'customers' AS table_name, count(*) AS row_count FROM olist.customers
    UNION ALL SELECT 'geolocation', count(*) FROM olist.geolocation
    UNION ALL SELECT 'order_items', count(*) FROM olist.order_items
    UNION ALL SELECT 'order_payments', count(*) FROM olist.order_payments
    UNION ALL SELECT 'order_reviews', count(*) FROM olist.order_reviews
    UNION ALL SELECT 'orders', count(*) FROM olist.orders
    UNION ALL SELECT 'products', count(*) FROM olist.products
    UNION ALL SELECT 'sellers', count(*) FROM olist.sellers
    UNION ALL SELECT 'category_translation', count(*) FROM olist.category_translation
) counts;
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="olist_analytics")
    parser.add_argument("--psql", help="Full path to psql; defaults to the Homebrew PostgreSQL 17 binary.")
    args = parser.parse_args()

    if args.psql:
        psql = args.psql
    else:
        prefix = subprocess.check_output(["brew", "--prefix", "postgresql@17"], text=True).strip()
        psql = str(Path(prefix) / "bin" / "psql")

    query_run = subprocess.run(
        [psql, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", args.database,
         "-f", str(ROOT / "sql" / "business_analysis_queries.sql")],
        cwd=ROOT, text=True, capture_output=True,
    )
    if query_run.returncode:
        raise SystemExit(f"Business query collection failed:\n{query_run.stderr.strip()}")

    result = subprocess.run(
        [psql, "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-d", args.database, "-c", SQL],
        cwd=ROOT, text=True, capture_output=True,
    )
    if result.returncode:
        raise SystemExit(f"PostgreSQL reconciliation query failed:\n{result.stderr.strip()}")
    database_metrics = json.loads(result.stdout.strip())
    python_metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    rfm_result = subprocess.run(
        [psql, "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-d", args.database, "-c", RFM_SQL],
        cwd=ROOT, text=True, capture_output=True,
    )
    if rfm_result.returncode:
        raise SystemExit(f"PostgreSQL RFM reconciliation query failed:\n{rfm_result.stderr.strip()}")
    sql_segments = {key: int(value) for key, value in json.loads(rfm_result.stdout.strip()).items()}
    python_segments = {
        row["segment"]: int(row["customers"])
        for _, row in pd.read_csv(SEGMENTS_PATH).iterrows()
    }
    rfm_matches = sql_segments == python_segments

    count_result = subprocess.run(
        [psql, "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-d", args.database, "-c", COUNT_SQL],
        cwd=ROOT, text=True, capture_output=True,
    )
    if count_result.returncode:
        raise SystemExit(f"PostgreSQL import count query failed:\n{count_result.stderr.strip()}")
    sql_counts = {key: int(value) for key, value in json.loads(count_result.stdout.strip()).items()}
    quality_rows = json.loads(QUALITY_PATH.read_text(encoding="utf-8"))
    file_to_table = {
        "olist_customers_dataset.csv": "customers",
        "olist_geolocation_dataset.csv": "geolocation",
        "olist_order_items_dataset.csv": "order_items",
        "olist_order_payments_dataset.csv": "order_payments",
        "olist_order_reviews_dataset.csv": "order_reviews",
        "olist_orders_dataset.csv": "orders",
        "olist_products_dataset.csv": "products",
        "olist_sellers_dataset.csv": "sellers",
        "product_category_name_translation.csv": "category_translation",
    }
    expected_counts = {file_to_table[row["file"]]: int(row["rows_after"]) for row in quality_rows}
    counts_match = sql_counts == expected_counts

    integer_keys = {"delivered_orders", "unique_delivered_customers", "repeat_delivered_customers"}
    currency_keys = {"merchandise_revenue_brl", "payment_value_brl"}
    comparisons = []
    for key, sql_value in database_metrics.items():
        python_value = python_metrics[key]
        tolerance = 0 if key in integer_keys else (.01 if key in currency_keys else 1e-6)
        difference = abs(float(sql_value) - float(python_value))
        status = "PASS" if difference <= tolerance else "FAIL"
        comparisons.append((key, python_value, sql_value, difference, tolerance, status))

    all_pass = all(row[-1] == "PASS" for row in comparisons) and rfm_matches and counts_match
    lines = [
        "# PostgreSQL and Python reconciliation",
        "",
        "The 35-query business analysis script executed successfully with `ON_ERROR_STOP=1`.",
        "The checks compare key PostgreSQL query outputs with `reports/analysis/eda_metrics.json`.",
        "Merchandise value is item price for delivered orders; freight is excluded. Review and payment totals are separate measures.",
        "",
        f"**Result: {'PASS' if all_pass else 'FAIL'}** — {sum(row[-1] == 'PASS' for row in comparisons)}/{len(comparisons)} headline measures matched within tolerance; RFM counts {'matched' if rfm_matches else 'did not match'}; imported table counts {'matched' if counts_match else 'did not match'}.",
        "",
        "| Measure | Python | PostgreSQL | Absolute difference | Tolerance | Status |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for key, python_value, sql_value, difference, tolerance, status in comparisons:
        lines.append(f"| `{key}` | {float(python_value):,.6f} | {float(sql_value):,.6f} | {difference:.8f} | {tolerance} | {status} |")
    lines += ["", "## RFM segment count comparison", "", "| Segment | Python | PostgreSQL | Status |", "|---|---:|---:|---|"]
    for segment in sorted(set(python_segments) | set(sql_segments)):
        py_count, sql_count = python_segments.get(segment, 0), sql_segments.get(segment, 0)
        lines.append(f"| {segment} | {py_count:,} | {sql_count:,} | {'PASS' if py_count == sql_count else 'FAIL'} |")
    lines += ["", "## Imported table row counts", "", "| Table | Expected processed rows | PostgreSQL rows | Status |", "|---|---:|---:|---|"]
    for table in sorted(expected_counts):
        expected, actual = expected_counts[table], sql_counts.get(table, -1)
        lines.append(f"| `{table}` | {expected:,} | {actual:,} | {'PASS' if expected == actual else 'FAIL'} |")
    lines += [
        "",
        "This validates headline arithmetic across tools. It does not validate every chart or query interpretation; see `documentation/sql_query_guide.md` for query-level definitions and caveats.",
        "",
    ]
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(next(line for line in lines if line.startswith("**Result:")))
    print(f"Saved {REPORT_PATH.relative_to(ROOT)}")
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
