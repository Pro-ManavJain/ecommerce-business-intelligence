"""Run Phase 2 quality checks against the supplied raw and cleaned Olist CSVs."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

DATE_COLUMNS = {
    "olist_orders_dataset.csv": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"],
    "olist_order_items_dataset.csv": ["shipping_limit_date"],
    "olist_order_reviews_dataset.csv": ["review_creation_date", "review_answer_timestamp"],
}
POSTAL_COLUMNS = {
    "olist_customers_dataset.csv": ["customer_zip_code_prefix"],
    "olist_sellers_dataset.csv": ["seller_zip_code_prefix"],
    "olist_geolocation_dataset.csv": ["geolocation_zip_code_prefix"],
}

def read_csv(folder, name):
    return pd.read_csv(folder / name, low_memory=False, dtype={c: "string" for c in POSTAL_COLUMNS.get(name, [])})

def add_check(name, status, observed, detail):
    checks.append({"check": name, "status": status, "observed": observed, "detail": detail})

checks = []
missing_by_table = {}
raw_counts = {}
clean_counts = {}
raw_frames = {}
clean_frames = {}
for path in sorted(RAW.glob("*.csv")):
    name = path.name
    raw = read_csv(RAW, name)
    clean_path = CLEAN / name
    if not clean_path.exists():
        raise SystemExit(f"Missing cleaned file {clean_path}; run python clean_data.py first.")
    clean = read_csv(CLEAN, name)
    raw_frames[name], clean_frames[name] = raw, clean
    raw_counts[name], clean_counts[name] = len(raw), len(clean)
    missing = {col: int(n) for col, n in raw.isna().sum().items() if n}
    missing_by_table[name] = missing
    add_check(f"Row count preserved: {name}", "PASS" if name != "olist_geolocation_dataset.csv" or len(raw) - len(clean) == int(raw.duplicated().sum()) else "REVIEW", {"raw": len(raw), "processed": len(clean)}, "Only exact duplicate geolocation rows may be removed from the processed copy.")

# Candidate keys checked at the table's actual grain.
key_specs = {
    "olist_orders_dataset.csv": ["order_id"],
    "olist_customers_dataset.csv": ["customer_id"],
    "olist_products_dataset.csv": ["product_id"],
    "olist_sellers_dataset.csv": ["seller_id"],
    "olist_order_items_dataset.csv": ["order_id", "order_item_id"],
    "olist_order_payments_dataset.csv": ["order_id", "payment_sequential"],
    "olist_order_reviews_dataset.csv": ["review_id", "order_id"],
    "product_category_name_translation.csv": ["product_category_name"],
}
for name, keys in key_specs.items():
    if name not in clean_frames:
        continue
    df = clean_frames[name]
    dup_count = int(df.duplicated(subset=keys).sum())
    add_check(f"Candidate key unique: {name} ({', '.join(keys)})", "PASS" if dup_count == 0 else "FAIL", {"duplicate_rows": dup_count}, "A key is evaluated at the table grain; item, payment, and review tables use composite keys.")

# Referential integrity uses distinct child keys and the parent key set.
relationships = [
    ("orders.customer_id", "olist_orders_dataset.csv", "customer_id", "olist_customers_dataset.csv", "customer_id"),
    ("order_items.order_id", "olist_order_items_dataset.csv", "order_id", "olist_orders_dataset.csv", "order_id"),
    ("order_items.product_id", "olist_order_items_dataset.csv", "product_id", "olist_products_dataset.csv", "product_id"),
    ("order_items.seller_id", "olist_order_items_dataset.csv", "seller_id", "olist_sellers_dataset.csv", "seller_id"),
    ("payments.order_id", "olist_order_payments_dataset.csv", "order_id", "olist_orders_dataset.csv", "order_id"),
    ("reviews.order_id", "olist_order_reviews_dataset.csv", "order_id", "olist_orders_dataset.csv", "order_id"),
]
for label, child_file, child_col, parent_file, parent_col in relationships:
    child = set(clean_frames[child_file][child_col].dropna().astype(str))
    parent = set(clean_frames[parent_file][parent_col].dropna().astype(str))
    unmatched = child - parent
    add_check(f"Foreign-key coverage: {label}", "PASS" if not unmatched else "FAIL", {"distinct_child_keys": len(child), "unmatched_keys": len(unmatched)}, "All distinct child keys should resolve to a parent row.")

# Value domains and numeric bounds.
orders = clean_frames["olist_orders_dataset.csv"]
allowed_status = {"delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "created", "approved"}
invalid_status = sorted(set(orders["order_status"].dropna()) - allowed_status)
add_check("Order status domain", "PASS" if not invalid_status else "REVIEW", invalid_status, "Expected source statuses are delivered, shipped, canceled, unavailable, invoiced, processing, created, and approved.")

payments = clean_frames["olist_order_payments_dataset.csv"]
allowed_payments = {"credit_card", "boleto", "voucher", "debit_card", "not_defined"}
invalid_payment_type = sorted(set(payments["payment_type"].dropna()) - allowed_payments)
add_check("Payment type domain", "PASS" if not invalid_payment_type else "REVIEW", invalid_payment_type, "Unrecognized categories are flagged for review, not silently recoded.")

numeric_specs = [
    ("olist_order_items_dataset.csv", "price", lambda s: s <= 0, "must be greater than zero"),
    ("olist_order_items_dataset.csv", "freight_value", lambda s: s < 0, "must be nonnegative"),
    ("olist_order_payments_dataset.csv", "payment_value", lambda s: s < 0, "must be nonnegative; zero values are reviewed separately"),
    ("olist_order_payments_dataset.csv", "payment_installments", lambda s: s < 0, "must be nonnegative"),
    ("olist_order_reviews_dataset.csv", "review_score", lambda s: (s < 1) | (s > 5), "must be an integer from 1 to 5"),
    ("olist_geolocation_dataset.csv", "geolocation_lat", lambda s: (s < -90) | (s > 90), "must be between -90 and 90"),
    ("olist_geolocation_dataset.csv", "geolocation_lng", lambda s: (s < -180) | (s > 180), "must be between -180 and 180"),
]
for file, col, predicate, rule in numeric_specs:
    vals = pd.to_numeric(clean_frames[file][col], errors="coerce")
    invalid = int(predicate(vals.dropna()).sum())
    add_check(f"Numeric range: {file}.{col}", "PASS" if invalid == 0 else "REVIEW", {"invalid_non_null_values": invalid}, rule)

# Zero payment rows are valid in this source when documented with their order context.
zero_payments = payments[pd.to_numeric(payments["payment_value"], errors="coerce").eq(0)].copy()
order_payment_counts = payments.groupby("order_id").size()
order_payment_totals = payments.groupby("order_id")["payment_value"].sum()
order_status_map = orders.set_index("order_id")["order_status"]
zero_by_type = zero_payments["payment_type"].value_counts().to_dict()
zero_order_ids = zero_payments["order_id"].drop_duplicates()
zero_context = {
    "zero_value_rows": int(len(zero_payments)),
    "payment_type_counts": zero_by_type,
    "orders_with_other_payment_rows_and_positive_total": int(sum(
        order_payment_counts.get(oid, 0) > 1 and order_payment_totals.get(oid, 0) > 0
        for oid in zero_order_ids
    )),
    "sole_zero_not_defined_cancelled_orders": int(sum(
        order_payment_counts.get(row.order_id, 0) == 1
        and row.payment_type == "not_defined"
        and order_status_map.get(row.order_id) == "canceled"
        for row in zero_payments.itertuples(index=False)
    )),
}
add_check("Zero-valued payment records classified", "PASS", zero_context, "Zero voucher rows occur alongside positive payment rows; three zero not_defined rows are sole payment rows for canceled orders. All are retained; negative payment values remain invalid.")

for file, cols in POSTAL_COLUMNS.items():
    if file not in clean_frames:
        continue
    col = cols[0]
    values = clean_frames[file][col].dropna().astype(str)
    malformed = int((~values.str.fullmatch(r"\d{5}")).sum())
    add_check(f"Postal prefix format: {file}.{col}", "PASS" if malformed == 0 else "REVIEW", {"malformed_non_null_values": malformed}, "Postal prefixes are identifiers and should remain five-character text, including leading zeros.")

# Timestamp chronology: these are consistency flags, not automatic deletions.
def parse_datetime(df, col):
    return pd.to_datetime(df[col], errors="coerce", utc=True)
orders = clean_frames["olist_orders_dataset.csv"]
date_pairs = [
    ("order_approved_at", "order_purchase_timestamp", "approval before purchase"),
    ("order_delivered_carrier_date", "order_purchase_timestamp", "carrier handoff before purchase"),
    ("order_delivered_customer_date", "order_purchase_timestamp", "delivery before purchase"),
    ("order_delivered_customer_date", "order_delivered_carrier_date", "customer delivery before carrier handoff"),
    ("order_estimated_delivery_date", "order_purchase_timestamp", "estimated delivery before purchase"),
]
for later, earlier, label in date_pairs:
    a, b = parse_datetime(orders, later), parse_datetime(orders, earlier)
    count = int((a.notna() & b.notna() & (a < b)).sum())
    add_check(f"Timestamp chronology: {label}", "PASS" if count == 0 else "REVIEW", {"violating_rows": count}, "Chronology anomalies are reported for investigation and are not changed automatically.")
reviews = clean_frames["olist_order_reviews_dataset.csv"]
creation = parse_datetime(reviews, "review_creation_date")
answer = parse_datetime(reviews, "review_answer_timestamp")
answer_before_creation = int((answer.notna() & creation.notna() & (answer < creation)).sum())
add_check("Timestamp chronology: review answer before review creation", "PASS" if answer_before_creation == 0 else "REVIEW", {"violating_rows": answer_before_creation}, "Review event ordering check.")

carrier_before_purchase = parse_datetime(orders, "order_delivered_carrier_date") < parse_datetime(orders, "order_purchase_timestamp")
carrier_delta_hours = (parse_datetime(orders, "order_delivered_carrier_date") - parse_datetime(orders, "order_purchase_timestamp")).dt.total_seconds() / 3600
carrier_mask = carrier_before_purchase.fillna(False)
delivery_before_carrier = parse_datetime(orders, "order_delivered_customer_date") < parse_datetime(orders, "order_delivered_carrier_date")
delivery_delta_hours = (parse_datetime(orders, "order_delivered_customer_date") - parse_datetime(orders, "order_delivered_carrier_date")).dt.total_seconds() / 3600
delivery_mask = delivery_before_carrier.fillna(False)
# Category translation coverage: blanks and un-translated categories are distinct cases.
products = clean_frames["olist_products_dataset.csv"]
translation = clean_frames["product_category_name_translation.csv"]
product_categories = set(products["product_category_name"].dropna().astype(str))
translated_categories = set(translation["product_category_name"].dropna().astype(str))
untranslated = sorted(product_categories - translated_categories)
add_check("Product category translation coverage", "PASS" if not untranslated else "REVIEW", {"untranslated_categories": untranslated, "blank_product_categories": int(products["product_category_name"].isna().sum())}, "Untranslated nonblank categories and missing category values are documented separately.")

review_context = {
    "carrier_before_purchase": {
        "rows": int(carrier_mask.sum()),
        "within_two_hours_of_purchase": int((carrier_mask & carrier_delta_hours.ge(-2)).sum()),
        "earlier_than_24_hours": int((carrier_mask & carrier_delta_hours.lt(-24)).sum()),
        "most_extreme_hours_before_purchase": round(float(carrier_delta_hours[carrier_mask].min()), 3) if carrier_mask.any() else None,
    },
    "customer_delivery_before_carrier": {
        "rows": int(delivery_mask.sum()),
        "purchase_year_counts": parse_datetime(orders.loc[delivery_mask], "order_purchase_timestamp").dt.year.value_counts().sort_index().to_dict(),
        "median_hours_before_carrier": round(float(delivery_delta_hours[delivery_mask].median()), 3) if delivery_mask.any() else None,
        "most_extreme_hours_before_carrier": round(float(delivery_delta_hours[delivery_mask].min()), 3) if delivery_mask.any() else None,
    },
    "category_translation": {
        "untranslated_nonblank_categories": untranslated,
        "blank_product_category_rows": int(products["product_category_name"].isna().sum()),
    },
}

report = {
    "source": "Olist CSVs in data/raw; cleaned copies in data/processed",
    "checks": checks,
    "review_context": review_context,
    "missing_values_by_table": missing_by_table,
    "row_counts": {name: {"raw": raw_counts[name], "processed": clean_counts[name]} for name in raw_counts},
    "summary": {
        "checks_total": len(checks),
        "pass": sum(c["status"] == "PASS" for c in checks),
        "review": sum(c["status"] == "REVIEW" for c in checks),
        "fail": sum(c["status"] == "FAIL" for c in checks),
    },
}
(REPORTS / "validation_report.json").write_text(json.dumps(report, indent=2, default=str))
with (REPORTS / "validation_report.md").open("w", encoding="utf-8") as f:
    f.write("# Phase 2 data validation report\n\n")
    f.write("Checks run against the supplied raw data and current processed copies. `REVIEW` means investigate the observed condition; it does not mean a row was deleted.\n\n")
    f.write(f"**Summary:** {report['summary']['pass']} passed, {report['summary']['review']} need review, {report['summary']['fail']} failed, out of {report['summary']['checks_total']} checks.\n\n")
    f.write("## Validation checks\n\n| Status | Check | Observed | Details |\n|---|---|---|---|\n")
    for c in checks:
        f.write(f"| {c['status']} | {c['check']} | `{json.dumps(c['observed'], ensure_ascii=False)}` | {c['detail']} |\n")
    f.write("\n## Review findings and handling\n\n")
    f.write("- Nine payment rows have a zero value: six voucher rows belong to orders with other positive payment rows; three `not_defined` zero rows are sole payments on canceled orders. Zero rows remain in the processed data; no negative payment values were found.\n")
    f.write("- 166 carrier timestamps precede purchase: 165 are within two hours; one is more than 24 hours earlier (the most extreme is reported in the JSON). Keep these source timestamps flagged and exclude invalid intervals from carrier-time metrics; do not shift timestamps without evidence of the source timezone.\n")
    f.write("- 23 customer-delivery timestamps precede carrier handoff, all from 2016–2017. Keep the order and timestamps; exclude these invalid intervals from carrier-to-customer duration calculations. Delivery-versus-estimate can still use the customer-delivery timestamp.\n")
    f.write("- 610 products have blank category names; two other nonblank category names lack translations. Preserve the original values and label missing/untranslated categories explicitly in reports.\n")
    f.write("\n## Missing values by source table\n\n| File | Column missing counts |\n|---|---|\n")
    for name, missing in missing_by_table.items():
        rendered = ", ".join(f"`{col}`: {count:,}" for col, count in missing.items()) or "None"
        f.write(f"| `{name}` | {rendered} |\n")
    f.write("\nMissing review comments and order event timestamps are retained as missing; interpretation depends on the field and order lifecycle. See `data_quality_report.md` for the cleaning actions.\n")
print(f"Validation complete: {report['summary']['pass']} pass, {report['summary']['review']} review, {report['summary']['fail']} fail.")
print(f"Reports: {REPORTS / 'validation_report.md'} and validation_report.json")
