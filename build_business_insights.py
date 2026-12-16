"""Recompute evidence used by the management report from processed Olist data."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"
ANALYSIS = ROOT / "reports" / "analysis"
REPORTS = ROOT / "reports"


def main() -> None:
    metrics = json.loads((ANALYSIS / "eda_metrics.json").read_text())
    orders = pd.read_csv(
        PROCESSED / "olist_orders_dataset.csv",
        usecols=[
            "order_id", "customer_id", "order_status", "order_purchase_timestamp",
            "order_delivered_customer_date", "order_estimated_delivery_date",
        ],
    )
    delivered = orders.loc[orders["order_status"].eq("delivered")].copy()
    delivered["delivered_at"] = pd.to_datetime(
        delivered["order_delivered_customer_date"], utc=True, errors="coerce"
    )
    delivered["estimated_at"] = pd.to_datetime(
        delivered["order_estimated_delivery_date"], utc=True, errors="coerce"
    )
    delivered["late"] = delivered["delivered_at"].gt(delivered["estimated_at"])

    reviews = pd.read_csv(
        PROCESSED / "olist_order_reviews_dataset.csv",
        usecols=["order_id", "review_score"],
    )
    # Multiple review rows can exist for an order. Collapse to one order-level
    # mean before joining to the one-row-per-order delivery table.
    review_by_order = reviews.groupby("order_id", as_index=False)["review_score"].mean()
    order_review = delivered[["order_id", "late"]].merge(
        review_by_order, how="left", on="order_id", validate="one_to_one"
    )
    review_summary = {}
    for label, frame in order_review.groupby("late", dropna=False):
        key = "late" if bool(label) else "on_time_or_early"
        scored = frame["review_score"].dropna()
        review_summary[key] = {
            "orders": int(frame["order_id"].nunique()),
            "reviewed_orders": int(scored.size),
            "mean_review_score": float(scored.mean()),
            "score_1_or_2_share_pct": float(scored.le(2).mean() * 100),
        }

    customers = pd.read_csv(
        PROCESSED / "olist_customers_dataset.csv",
        usecols=["customer_id", "customer_unique_id"],
    )
    customer_orders = delivered[["order_id", "customer_id"]].merge(
        customers, how="left", on="customer_id", validate="many_to_one"
    )
    frequency = customer_orders.groupby("customer_unique_id")["order_id"].nunique()
    repeat_customers = int(frequency.ge(2).sum())
    unique_customers = int(frequency.size)

    items = pd.read_csv(
        PROCESSED / "olist_order_items_dataset.csv",
        usecols=["order_id", "seller_id", "price"],
    )
    item_totals = items.groupby("order_id", as_index=False).agg(
        merchandise_value=("price", "sum"), seller_count=("seller_id", "nunique")
    )
    item_totals = item_totals.merge(
        delivered[["order_id", "late"]], how="inner", on="order_id", validate="one_to_one"
    )

    # Seller delay rates use delivered orders with exactly one distinct seller,
    # so order-level delivery results are not attributed ambiguously.
    seller_order = items[["order_id", "seller_id"]].drop_duplicates()
    seller_counts = seller_order.groupby("order_id")["seller_id"].nunique()
    single_seller_order_ids = seller_counts.index[seller_counts.eq(1)]
    single_seller_orders = seller_order.loc[
        seller_order["order_id"].isin(single_seller_order_ids)
    ].merge(
        delivered[["order_id", "late"]], how="inner", on="order_id", validate="one_to_one"
    )
    seller_scorecard = (
        single_seller_orders.groupby("seller_id", as_index=False)
        .agg(delivered_orders=("order_id", "nunique"), late_rate_pct=("late", "mean"))
    )
    seller_scorecard["late_rate_pct"] *= 100
    seller_scorecard = seller_scorecard.loc[seller_scorecard["delivered_orders"].ge(50)]
    seller_scorecard = seller_scorecard.sort_values(
        ["late_rate_pct", "delivered_orders"], ascending=[False, False]
    )
    seller_scorecard.to_csv(REPORTS / "seller_delivery_scorecard_50plus.csv", index=False)

    categories = pd.read_csv(ANALYSIS / "category_performance.csv")
    categories = categories.sort_values("merchandise_value", ascending=False)
    top_five_revenue = float(categories.head(5)["merchandise_value"].sum())
    top_category_rows = categories.head(5).to_dict(orient="records")

    regions = pd.read_csv(ANALYSIS / "regional_performance.csv")
    regions = regions.sort_values("merchandise_value", ascending=False)
    regional_delivery = pd.read_csv(ANALYSIS / "regional_delivery.csv")
    regional_delivery = regional_delivery.sort_values("late_pct", ascending=False)
    regional_delivery_100 = regional_delivery.loc[
        regional_delivery["delivered_orders"].ge(100)
    ].sort_values("late_pct", ascending=False)

    payments = pd.read_csv(ANALYSIS / "payment_performance.csv")
    payment_total = float(payments["payment_value"].sum())
    credit_card = payments.loc[payments["payment_type"].eq("credit_card")].iloc[0]

    segment_counts = pd.read_csv(ANALYSIS / "rfm_customer_counts.csv")
    segment_counts = segment_counts.to_dict(orient="records")

    output = {
        "definitions": {
            "revenue": "Sum of item price for delivered orders. Freight excluded.",
            "customer_identity": "customer_unique_id, grouped across order-level customer_id records.",
            "late": "Customer delivery timestamp later than estimated delivery timestamp.",
            "review_join": "Mean review score per order, then one-to-one join to delivered orders.",
            "seller_delivery": "Delivered orders with exactly one distinct seller; seller results require at least 50 such orders.",
            "payment_value": "Recorded payment rows across order statuses; can differ from delivered merchandise value.",
        },
        "delivered_merchandise_revenue_brl": float(metrics["merchandise_revenue_brl"]),
        "delivered_orders": int(metrics["delivered_orders"]),
        "average_order_value_brl": float(metrics["average_order_value_brl"]),
        "unique_delivered_customers": unique_customers,
        "repeat_delivered_customers": repeat_customers,
        "repeat_delivered_customer_rate_pct": repeat_customers / unique_customers * 100,
        "single_order_customer_count": int(frequency.eq(1).sum()),
        "single_order_customer_share_pct": float(frequency.eq(1).mean() * 100),
        "mean_valid_delivery_days": float(metrics["mean_valid_purchase_to_delivery_days"]),
        "late_delivery_rate_pct": float(metrics["late_rate_among_delivered_pct"]),
        "late_review_comparison": review_summary,
        "top_five_category_revenue_share_pct": top_five_revenue / float(categories["merchandise_value"].sum()) * 100,
        "top_five_categories": top_category_rows,
        "highest_revenue_state": regions.iloc[0].to_dict(),
        "highest_late_rate_states_min_100_orders": regional_delivery_100.head(5).to_dict(orient="records"),
        "credit_card_payment_value_share_pct": float(credit_card["payment_value"]) / payment_total * 100,
        "rfm_segment_counts": segment_counts,
        "single_seller_orders_in_delivery_scorecard": int(single_seller_orders["order_id"].nunique()),
        "sellers_with_50plus_single_seller_orders": int(seller_scorecard.shape[0]),
        "seller_delivery_outliers": seller_scorecard.head(10).to_dict(orient="records"),
        "source_period_end": str(metrics["customer_cutoff_timestamp"]),
    }
    (REPORTS / "business_insight_metrics.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n"
    )
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
