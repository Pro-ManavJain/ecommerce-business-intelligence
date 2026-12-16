"""Reproducible EDA for Olist, with measures kept at their correct grain."""
from pathlib import Path
import json
import os
import warnings

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(ROOT / ".cache"))
Path(os.environ["MPLCONFIGDIR"]).mkdir(parents=True, exist_ok=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

DATA = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)
warnings.filterwarnings("ignore", category=UserWarning, module="seaborn")
sns.set_theme(style="whitegrid", palette="deep")


def load(name):
    return pd.read_csv(DATA / name, low_memory=False)


def run_eda():
    orders = load("olist_orders_dataset.csv")
    items = load("olist_order_items_dataset.csv")
    customers = load("olist_customers_dataset.csv")
    products = load("olist_products_dataset.csv")
    sellers = load("olist_sellers_dataset.csv")
    payments = load("olist_order_payments_dataset.csv")
    reviews = load("olist_order_reviews_dataset.csv")
    translation = load("product_category_name_translation.csv")

    date_cols = [c for c in orders.columns if c.endswith(("timestamp", "_at", "_date"))]
    for col in date_cols:
        orders[col] = pd.to_datetime(orders[col], errors="coerce", utc=True)
    orders["purchase_month"] = orders.order_purchase_timestamp.dt.tz_localize(None).dt.to_period("M").astype("string")
    orders["purchase_year"] = orders.order_purchase_timestamp.dt.year
    orders["purchase_weekday"] = orders.order_purchase_timestamp.dt.day_name()
    orders["purchase_hour"] = orders.order_purchase_timestamp.dt.hour

    # Item price is merchandise value. Freight is excluded and called out explicitly.
    order_merch = items.groupby("order_id", as_index=False).agg(
        merchandise_value=("price", "sum"), item_count=("order_item_id", "count"),
        freight_value=("freight_value", "sum"))
    delivered = orders.loc[orders.order_status.eq("delivered")].merge(
        order_merch, on="order_id", how="left", validate="one_to_one")
    delivered["merchandise_value"] = delivered.merchandise_value.fillna(0)
    monthly = delivered.groupby("purchase_month", as_index=False).agg(
        revenue=("merchandise_value", "sum"), orders=("order_id", "nunique"),
        customers=("customer_id", "nunique"))
    monthly["aov"] = monthly.revenue / monthly.orders.replace(0, np.nan)

    item_detail = items.merge(products, on="product_id", how="left", validate="many_to_one")
    item_detail = item_detail.merge(translation, on="product_category_name", how="left", validate="many_to_one")
    item_detail["category"] = item_detail.product_category_name_english.fillna(
        item_detail.product_category_name).fillna("(missing category)")
    delivered_item = item_detail.merge(orders.loc[orders.order_status.eq("delivered"), ["order_id", "order_purchase_timestamp", "customer_id"]],
                                       on="order_id", how="inner", validate="many_to_one")
    category = delivered_item.groupby("category", as_index=False).agg(
        merchandise_value=("price", "sum"), units=("order_item_id", "count"), products=("product_id", "nunique"))
    category = category.sort_values("merchandise_value", ascending=False).reset_index(drop=True)
    product_perf = delivered_item.groupby("product_id", as_index=False).agg(
        merchandise_value=("price", "sum"), units=("order_item_id", "count"))
    seller_perf = items.merge(orders.loc[orders.order_status.eq("delivered"), ["order_id"]], on="order_id", validate="many_to_one")
    seller_perf = seller_perf.groupby("seller_id", as_index=False).agg(
        merchandise_value=("price", "sum"), units=("order_item_id", "count"), orders=("order_id", "nunique"))
    seller_perf = seller_perf.merge(sellers, on="seller_id", how="left", validate="one_to_one")

    customer_orders = orders.merge(customers[["customer_id", "customer_unique_id", "customer_state"]],
                                   on="customer_id", how="left", validate="many_to_one")
    customer_delivered = customer_orders.loc[customer_orders.order_status.eq("delivered")].copy()
    customer_delivered = customer_delivered.merge(order_merch[["order_id", "merchandise_value"]],
                                                  on="order_id", how="left", validate="one_to_one")
    customer_delivered["merchandise_value"] = customer_delivered.merchandise_value.fillna(0)
    frequency = customer_delivered.groupby("customer_unique_id", as_index=False).agg(
        frequency=("order_id", "nunique"), monetary=("merchandise_value", "sum"),
        last_purchase=("order_purchase_timestamp", "max"), first_purchase=("order_purchase_timestamp", "min"))
    cutoff = customer_delivered.order_purchase_timestamp.max()
    frequency["recency_days"] = (cutoff - frequency.last_purchase).dt.total_seconds() / 86400
    # Tie-preserving percentile cut points for R and M, matching percentile_cont in SQL.
    # Frequency uses explicit count bands; rank-based qcut would arbitrarily label
    # many one-order buyers as high frequency.
    def quartile_score(values, ascending=True):
        q25, q50, q75 = values.quantile([.25, .50, .75]).tolist()
        if ascending:
            return np.select([values.le(q25), values.le(q50), values.le(q75)], [1, 2, 3], default=4).astype(int)
        return np.select([values.le(q25), values.le(q50), values.le(q75)], [4, 3, 2], default=1).astype(int)

    frequency["r_score"] = quartile_score(frequency.recency_days, ascending=False)
    frequency["f_score"] = np.select(
        [frequency.frequency.le(1), frequency.frequency.eq(2), frequency.frequency.between(3, 4), frequency.frequency.ge(5)],
        [1, 2, 3, 4]).astype(int)
    frequency["m_score"] = quartile_score(frequency.monetary, ascending=True)
    frequency["rfm_score"] = frequency.r_score.astype(str) + frequency.f_score.astype(str) + frequency.m_score.astype(str)
    frequency["segment"] = np.select(
        [(frequency.r_score >= 3) & (frequency.f_score >= 3),
         (frequency.r_score >= 3) & (frequency.f_score <= 2),
         (frequency.r_score <= 2) & (frequency.f_score >= 3),
         frequency.r_score <= 2],
        ["Loyal / high-frequency", "Recent / low-frequency", "At risk / previously frequent", "Needs reactivation"],
        default="Other")
    segment = frequency.groupby("segment", as_index=False).agg(
        customers=("customer_unique_id", "nunique"), avg_orders=("frequency", "mean"),
        avg_monetary=("monetary", "mean"), avg_recency_days=("recency_days", "mean"))

    # Cohort retention uses customer_unique_id to avoid treating each order-level customer_id as a person.
    cohort_base = customer_delivered[["customer_unique_id", "order_id", "order_purchase_timestamp"]].dropna().copy()
    cohort_base["order_month"] = cohort_base.order_purchase_timestamp.dt.tz_localize(None).dt.to_period("M")
    first_month = cohort_base.groupby("customer_unique_id").order_month.min().rename("cohort_month")
    cohort_base = cohort_base.join(first_month, on="customer_unique_id")
    cohort_base["cohort_index"] = ((cohort_base.order_month.dt.year - cohort_base.cohort_month.dt.year) * 12
                                  + cohort_base.order_month.dt.month - cohort_base.cohort_month.dt.month)
    cohort = cohort_base.groupby(["cohort_month", "cohort_index"]).customer_unique_id.nunique().unstack(fill_value=0)
    cohort_retention = cohort.div(cohort.iloc[:, 0], axis=0).where(cohort.iloc[:, 0].ne(0))

    # Aggregate all fact tables before attaching them to orders to prevent fan-out.
    payment_order = payments.groupby("order_id", as_index=False).agg(payment_value=("payment_value", "sum"))
    payment_type = payments.groupby("payment_type", as_index=False).agg(
        payment_value=("payment_value", "sum"), payment_rows=("payment_type", "size"),
        orders=("order_id", "nunique"))
    review_order = reviews.groupby("order_id", as_index=False).agg(review_score=("review_score", "mean"))
    ops = orders.merge(review_order, on="order_id", how="left", validate="one_to_one")
    ops["actual_delivery_days"] = (ops.order_delivered_customer_date - ops.order_purchase_timestamp).dt.total_seconds() / 86400
    ops["carrier_to_customer_days"] = (ops.order_delivered_customer_date - ops.order_delivered_carrier_date).dt.total_seconds() / 86400
    # Invalid negative duration is kept in source data but excluded from duration averages.
    ops.loc[ops.actual_delivery_days.lt(0), "actual_delivery_days"] = np.nan
    ops.loc[ops.carrier_to_customer_days.lt(0), "carrier_to_customer_days"] = np.nan
    ops["late"] = ops.order_delivered_customer_date.notna() & ops.order_estimated_delivery_date.notna() & (ops.order_delivered_customer_date > ops.order_estimated_delivery_date)
    ops["delivery_result"] = np.select([ops.order_delivered_customer_date.isna(), ops.late], ["Not delivered", "Late"], default="On time / early")
    geo = customer_delivered.groupby("customer_state", as_index=False).agg(
        orders=("order_id", "nunique"), merchandise_value=("merchandise_value", "sum"))
    delivered_ops = ops.loc[ops.order_status.eq("delivered") & ops.order_delivered_customer_date.notna()].copy()
    state_delivery = delivered_ops.merge(customer_orders[["order_id", "customer_state"]], on="order_id", how="left", validate="one_to_one")
    state_delivery = state_delivery.groupby("customer_state", as_index=False).agg(
        delivered_orders=("order_id", "nunique"), late_pct=("late", lambda s: s.mean() * 100),
        avg_delivery_days=("actual_delivery_days", "mean"))

    # Cohort summaries and aggregated outputs are safe to publish; no customer/order row exports.
    tables = {
        "monthly_sales.csv": monthly, "category_performance.csv": category,
        "top_products.csv": product_perf.sort_values("merchandise_value", ascending=False).head(100),
        "seller_performance.csv": seller_perf, "customer_segments.csv": segment,
        "rfm_customer_counts.csv": segment[["segment", "customers"]],
        "cohort_retention.csv": cohort_retention.reset_index(), "regional_performance.csv": geo,
        "regional_delivery.csv": state_delivery, "payment_performance.csv": payment_type,
    }
    for filename, frame in tables.items():
        frame.to_csv(OUT / filename, index=False)

    chart_count = 0
    def savefig(name):
        nonlocal chart_count
        plt.tight_layout()
        plt.savefig(OUT / name, dpi=150, bbox_inches="tight")
        plt.close()
        chart_count += 1

    # 1-3: sales trends and time patterns.
    fig, ax = plt.subplots(figsize=(12, 5)); ax.plot(monthly.purchase_month, monthly.revenue, marker="o"); ax.set(title="Merchandise revenue by purchase month (delivered orders)", xlabel="Purchase month", ylabel="Item price total (BRL)"); ax.tick_params(axis="x", rotation=60); savefig("eda_01_monthly_revenue.png")
    fig, ax = plt.subplots(figsize=(12, 5)); ax.bar(monthly.purchase_month, monthly.orders, color="#4C78A8"); ax.set(title="Delivered order volume by purchase month", xlabel="Purchase month", ylabel="Distinct orders"); ax.tick_params(axis="x", rotation=60); savefig("eda_02_monthly_orders.png")
    dow = delivered.groupby("purchase_weekday").order_id.nunique().reindex(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
    fig, ax = plt.subplots(figsize=(9, 4)); dow.plot(kind="bar", ax=ax); ax.set(title="Delivered orders by purchase weekday", xlabel="Weekday", ylabel="Distinct orders"); savefig("eda_03_weekday_orders.png")
    # 4-6: category/product/geography.
    topcat = category.nlargest(15, "merchandise_value").sort_values("merchandise_value")
    fig, ax = plt.subplots(figsize=(10, 7)); ax.barh(topcat.category, topcat.merchandise_value); ax.set(title="Top 15 categories by merchandise value", xlabel="Item price total (BRL)", ylabel="Translated category"); savefig("eda_04_category_revenue.png")
    fig, ax = plt.subplots(figsize=(10, 5)); sns.histplot(items.price.clip(upper=items.price.quantile(.99)), bins=40, ax=ax); ax.set(title="Item price distribution (display capped at 99th percentile)", xlabel="Item price (BRL; display capped)", ylabel="Order items"); savefig("eda_05_item_price_distribution.png")
    topstate = geo.nlargest(12, "merchandise_value").sort_values("merchandise_value")
    fig, ax = plt.subplots(figsize=(9, 6)); ax.barh(topstate.customer_state, topstate.merchandise_value); ax.set(title="Top customer states by merchandise value", xlabel="Item price total (BRL)", ylabel="Brazilian state"); savefig("eda_06_state_revenue.png")
    fig, ax = plt.subplots(figsize=(10, 6)); ax.scatter(geo.orders, geo.merchandise_value); 
    for r in geo.nlargest(5, "merchandise_value").itertuples(): ax.annotate(r.customer_state, (r.orders, r.merchandise_value))
    ax.set(title="Regional order volume versus merchandise value", xlabel="Delivered orders", ylabel="Item price total (BRL)"); savefig("eda_07_region_orders_vs_revenue.png")
    # 8-11: customer value and retention.
    fig, ax = plt.subplots(figsize=(9, 4)); segment.sort_values("customers").plot.barh(x="segment", y="customers", legend=False, ax=ax); ax.set(title="Delivered-customer RFM segment size", xlabel="Distinct customers", ylabel="RFM segment"); savefig("eda_08_rfm_segment_size.png")
    fig, ax = plt.subplots(figsize=(9, 5)); sns.scatterplot(data=frequency.sample(min(len(frequency), 10000), random_state=7), x="frequency", y="monetary", hue="segment", alpha=.55, ax=ax); ax.set(title="Customer order frequency versus merchandise spend (sample for display)", xlabel="Delivered orders per customer", ylabel="Merchandise value per customer (BRL)"); savefig("eda_09_customer_frequency_value.png")
    fig, ax = plt.subplots(figsize=(9, 4)); sns.boxplot(data=frequency, x="segment", y="recency_days", showfliers=False, ax=ax); ax.tick_params(axis="x", rotation=25); ax.set(title="Recency by RFM segment (outliers hidden for readability)", xlabel="RFM segment", ylabel="Days since last delivered purchase"); savefig("eda_10_recency_by_segment.png")
    fig, ax = plt.subplots(figsize=(12, 7)); sns.heatmap(cohort_retention.iloc[:,:13], annot=True, fmt=".0%", cmap="Blues", vmin=0, vmax=1, ax=ax); ax.set(title="Monthly customer cohort retention", xlabel="Months since first delivered purchase", ylabel="First purchase cohort"); savefig("eda_11_cohort_retention.png")
    # 12-14: products and sellers.
    topprod = product_perf.nlargest(15, "merchandise_value").sort_values("merchandise_value")
    fig, ax = plt.subplots(figsize=(10, 7)); ax.barh(topprod.product_id, topprod.merchandise_value); ax.set(title="Top 15 products by merchandise value", xlabel="Item price total (BRL)", ylabel="Product ID"); savefig("eda_12_top_products.png")
    topseller = seller_perf.nlargest(15, "merchandise_value").sort_values("merchandise_value")
    fig, ax = plt.subplots(figsize=(10, 7)); ax.barh(topseller.seller_id, topseller.merchandise_value); ax.set(title="Top 15 sellers by merchandise value", xlabel="Item price total (BRL)", ylabel="Seller ID"); savefig("eda_13_top_sellers.png")
    fig, ax = plt.subplots(figsize=(9, 5)); sns.scatterplot(data=seller_perf, x="orders", y="merchandise_value", size="units", sizes=(10, 180), alpha=.6, legend=False, ax=ax); ax.set(title="Seller delivered-order count versus merchandise value", xlabel="Distinct delivered orders", ylabel="Item price total (BRL)"); savefig("eda_14_seller_orders_vs_value.png")
    # 15-17: operations, satisfaction, payments.
    fig, ax = plt.subplots(figsize=(9, 5)); sns.histplot(ops.actual_delivery_days.dropna().clip(upper=ops.actual_delivery_days.quantile(.99)), bins=40, ax=ax); ax.set(title="Purchase-to-delivery time (display capped at 99th percentile)", xlabel="Days; display capped", ylabel="Delivered orders"); savefig("eda_15_delivery_time.png")
    late = state_delivery.nlargest(12, "delivered_orders").sort_values("late_pct")
    fig, ax = plt.subplots(figsize=(9, 6)); ax.barh(late.customer_state, late.late_pct); ax.set(title="Late-delivery rate in states with the most delivered orders", xlabel="Late delivered orders (%)", ylabel="Customer state"); savefig("eda_16_late_delivery_by_state.png")
    fig, ax = plt.subplots(figsize=(8, 4)); sns.countplot(data=reviews, x="review_score", order=[1,2,3,4,5], ax=ax); ax.set(title="Review score distribution", xlabel="Review score (1–5)", ylabel="Review rows"); savefig("eda_17_review_scores.png")
    review_ops = delivered_ops.loc[delivered_ops.review_score.notna()].copy(); review_ops["delivery_result"] = review_ops.delivery_result.astype(str)
    fig, ax = plt.subplots(figsize=(8, 5)); sns.boxplot(data=review_ops, x="review_score", y="actual_delivery_days", showfliers=False, ax=ax); ax.set(title="Delivery time by order review score", xlabel="Average order review score", ylabel="Purchase-to-delivery days"); savefig("eda_18_delivery_vs_review.png")
    pt = payment_type.sort_values("payment_value", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5)); ax.bar(pt.payment_type, pt.payment_value); ax.tick_params(axis="x", rotation=25); ax.set(title="Payment value by payment type", xlabel="Payment type", ylabel="Payment total (BRL)"); savefig("eda_19_payment_type_value.png")
    installments = payments.loc[payments.payment_type.eq("credit_card")].groupby("payment_installments").order_id.nunique().sort_index()
    fig, ax = plt.subplots(figsize=(10, 4)); installments.head(18).plot.bar(ax=ax); ax.set(title="Credit-card orders by installment count (first 18 counts)", xlabel="Installments", ylabel="Distinct orders"); savefig("eda_20_credit_card_installments.png")
    # Delivery delay/review association at order grain; descriptive, not causal.
    fig, ax = plt.subplots(figsize=(8, 4)); sns.boxplot(data=review_ops, x="delivery_result", y="review_score", showfliers=False, ax=ax); ax.set(title="Review scores by delivery result", xlabel="Delivery result vs estimate", ylabel="Average order review score"); savefig("eda_21_delivery_result_review.png")

    repeat_customers = int((frequency.frequency >= 2).sum())
    metrics = {
        "revenue_definition": "Sum of order-item price for delivered orders only; excludes freight, payment rows are not used as revenue.",
        "merchandise_revenue_brl": float(delivered.merchandise_value.sum()),
        "delivered_orders": int(delivered.order_id.nunique()),
        "average_order_value_brl": float(delivered.merchandise_value.mean()),
        "unique_delivered_customers": int(frequency.customer_unique_id.nunique()),
        "repeat_delivered_customers": repeat_customers,
        "repeat_customer_rate_pct": float(repeat_customers / max(len(frequency), 1) * 100),
        "mean_valid_purchase_to_delivery_days": float(delivered_ops.actual_delivery_days.mean()),
        "late_rate_among_delivered_pct": float(delivered_ops["late"].mean() * 100),
        "average_review_score": float(reviews.review_score.mean()),
        "review_count": int(reviews.review_score.notna().sum()),
        "payment_value_brl": float(payments.payment_value.sum()),
        "visualizations_created": chart_count,
        "customer_cutoff_timestamp": str(cutoff),
        "notes": ["Customer metrics use customer_unique_id; customer_id is order-level in this source.",
                  "R and M scores use tie-preserving percentile_cont-style quartile cut points; F score uses explicit delivered-order-count bands (1, 2, 3–4, 5+).",
                  "Cohorts are based on first delivered purchase month; months with incomplete follow-up are right-censored.",
                  "Late means customer delivery timestamp is later than the estimated delivery timestamp.",
                  "Negative source delivery intervals are excluded from duration calculations, not deleted from source tables."]
    }
    (OUT / "eda_metrics.json").write_text(json.dumps(metrics, indent=2))
    pd.Series({
        "merchandise_revenue_item_price_sum": metrics["merchandise_revenue_brl"],
        "delivered_order_count": metrics["delivered_orders"],
        "aov_item_price_per_delivered_order": metrics["average_order_value_brl"],
        "unique_delivered_customers": metrics["unique_delivered_customers"],
        "repeat_delivered_customers": metrics["repeat_delivered_customers"],
        "repeat_delivered_customer_rate_pct": metrics["repeat_customer_rate_pct"],
        "mean_valid_purchase_to_delivery_days": metrics["mean_valid_purchase_to_delivery_days"],
        "late_delivered_order_pct": metrics["late_rate_among_delivered_pct"],
        "average_review_score_all_review_rows": metrics["average_review_score"],
        "payment_value_all_statuses": metrics["payment_value_brl"],
    }, name="value").to_csv(OUT / "summary_metrics.csv", index_label="metric")

    findings = [
        "# Exploratory analysis: measured findings and interpretation",
        "",
        "## Definitions and scope",
        "",
        "Revenue is the sum of item `price` for delivered orders; freight is excluded. Payment amounts are analyzed separately and are not added to item revenue. Customer counts use `customer_unique_id` because `customer_id` represents the customer record associated with an order in this dataset. RFM and cohort results use delivered orders. Cohort values at the end of the observation window are right-censored.",
        "",
        "## Measured summary",
        "",
    ]
    findings += [f"- **{k.replace('_', ' ').title()}:** {v:,.2f}" if isinstance(v, float) else f"- **{k.replace('_', ' ').title()}:** {v:,}" if isinstance(v, int) else f"- **{k.replace('_', ' ').title()}:** {v}" for k, v in metrics.items() if k != "notes"]
    findings += ["", "## Evidence-led observations", "",
                 f"- Highest merchandise-revenue category in delivered orders: **{category.loc[category.merchandise_value.idxmax(), 'category']}** (BRL {category.merchandise_value.max():,.2f}). This is an observed concentration; it does not establish profitability because product costs and marketing costs are not in the source data.",
                 f"- The largest customer RFM segment by count is **{segment.loc[segment.customers.idxmax(), 'segment']}** ({int(segment.customers.max()):,} unique customers). Segment labels are descriptive quartile-based groupings, not predictive scores.",
                 f"- The highest-revenue customer state is **{geo.loc[geo.merchandise_value.idxmax(), 'customer_state']}** (BRL {geo.merchandise_value.max():,.2f}). State revenue is not adjusted for population or market size.",
                 f"- The payment type with highest recorded payment value is **{payment_type.loc[payment_type.payment_value.idxmax(), 'payment_type']}** (BRL {payment_type.payment_value.max():,.2f}). Orders can have multiple payment rows or types.",
                 "- Delivery and review comparisons are observational associations. They do not establish that delays caused a review score.",
                 "", "## Limitations", "",
                 "Olist is a historical Brazilian marketplace sample, not a current operating dataset. The source has no product costs, seller costs, customer acquisition costs, or marketing exposure, so gross margin, CLV, and causal campaign impact cannot be calculated. Payment totals and merchandise totals represent different concepts. Small late-period cohorts have less follow-up time.",
                 "", "## Visualizations", "",
                 "See the `eda_*.png` files in this folder. Each chart is generated from processed source data by `eda_analysis.py`.", ""]
    (ROOT / "reports" / "eda_key_findings.md").write_text("\n".join(findings), encoding="utf-8")
    print(f"EDA complete: {chart_count} charts; findings: reports/eda_key_findings.md")
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    run_eda()
