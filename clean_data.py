"""Conservative cleaning with an audit log; raw CSVs remain untouched."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REP = ROOT / "reports"
OUT.mkdir(parents=True, exist_ok=True)
REP.mkdir(parents=True, exist_ok=True)
if not list(RAW.glob("*.csv")):
    raise SystemExit("No raw CSVs found. Run python prepare_dataset.py first.")

DATE_COLS = {
    "olist_orders_dataset.csv": [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "olist_order_reviews_dataset.csv": ["review_creation_date", "review_answer_timestamp"],
    "olist_order_items_dataset.csv": ["shipping_limit_date"],
}
POSTAL_COLS = {
    "olist_customers_dataset.csv": ["customer_zip_code_prefix"],
    "olist_sellers_dataset.csv": ["seller_zip_code_prefix"],
    "olist_geolocation_dataset.csv": ["geolocation_zip_code_prefix"],
}
report = []
for src in sorted(RAW.glob("*.csv")):
    postal_cols = POSTAL_COLS.get(src.name, [])
    df = pd.read_csv(src, low_memory=False, dtype={c: "string" for c in postal_cols})
    before = len(df)
    nulls_before = {c: int(n) for c, n in df.isna().sum().items() if n}
    duplicates_before = int(df.duplicated().sum())
    date_parse = {}

    # Postal prefixes identify places; preserve their leading zeros.
    for col in postal_cols:
        if col in df.columns:
            df[col] = df[col].str.strip().str.zfill(5)

    # Parse timestamps; report failed non-empty values separately from source nulls.
    for col in DATE_COLS.get(src.name, []):
        if col in df.columns:
            missing_before = int(df[col].isna().sum())
            parsed = pd.to_datetime(df[col], errors="coerce", utc=True)
            date_parse[col] = {
                "source_missing": missing_before,
                "parse_failures": int(parsed.isna().sum()) - missing_before,
            }
            df[col] = parsed

    removed = 0
    rationale = None
    if src.name == "olist_geolocation_dataset.csv":
        # Exact full-row repeats contain no additional mapping information.
        # Distinct coordinates for each postal prefix are retained.
        df = df.drop_duplicates(keep="first").copy()
        removed = before - len(df)
        rationale = (
            "Removed exact duplicate full rows from processed copy only; "
            "retained every distinct coordinate, city and state record."
        )

    df.to_csv(OUT / src.name, index=False)
    report.append({
        "file": src.name,
        "rows_before": before,
        "rows_after": len(df),
        "exact_duplicate_rows_flagged_before_cleaning": duplicates_before,
        "rows_removed_from_processed_copy": removed,
        "removal_rationale": rationale,
        "null_cells_before": sum(nulls_before.values()),
        "nulls_by_column_before": nulls_before,
        "date_parse_results": date_parse,
        "postal_prefix_columns_preserved_as_text": postal_cols,
    })

(REP / "data_quality_report.json").write_text(json.dumps(report, indent=2))
with (REP / "data_quality_report.md").open("w", encoding="utf-8") as f:
    f.write("# Data cleaning and validation log\n\n")
    f.write("Raw files were not changed. Cleaned copies are in `data/processed/`.\n\n")
    f.write("| File | Rows before | Rows after | Exact duplicates flagged | Rows removed |\n|---|---:|---:|---:|---:|\n")
    for row in report:
        f.write(
            f"| `{row['file']}` | {row['rows_before']:,} | {row['rows_after']:,} | "
            f"{row['exact_duplicate_rows_flagged_before_cleaning']:,} | "
            f"{row['rows_removed_from_processed_copy']:,} |\n"
        )
    f.write("\n## Cleaning decisions\n\n")
    f.write("- Postal prefixes are five-character text values, preserving leading zeros.\n")
    f.write("- Exact duplicate full rows were removed only from the processed geolocation copy. Distinct coordinates per prefix remain.\n")
    f.write("- Known timestamps are parsed as UTC. Source missing values remain missing; parse failures are reported by column in the JSON report.\n")
    f.write("- Other records were not deleted or imputed.\n")
print(pd.DataFrame([
    {k: row[k] for k in ["file", "rows_before", "rows_after", "exact_duplicate_rows_flagged_before_cleaning", "rows_removed_from_processed_copy", "null_cells_before"]}
    for row in report
]).to_string(index=False))
print("\nWrote reports/data_quality_report.json and reports/data_quality_report.md")
print("Raw CSVs were preserved.")
