"""Profile every source CSV with streaming stdlib CSV parsing; writes measured Phase 1 artifacts."""
from pathlib import Path
import csv, json, re
ROOT=Path(__file__).resolve().parent; RAW=ROOT/'data'/'raw'; OUT=ROOT/'reports'; DOC=ROOT/'documentation'
OUT.mkdir(exist_ok=True); DOC.mkdir(exist_ok=True)
files=sorted(RAW.glob('*.csv'))
if not files: raise SystemExit('No CSV files found. Run python download_dataset.py first.')

# Values retained only for keys needed for uniqueness and referential checks.
key_cols={
 'olist_orders_dataset.csv':['order_id','customer_id'],
 'olist_customers_dataset.csv':['customer_id','customer_unique_id','customer_zip_code_prefix'],
 'olist_order_items_dataset.csv':['order_id','order_item_id','product_id','seller_id'],
 'olist_order_payments_dataset.csv':['order_id','payment_sequential'],
 'olist_order_reviews_dataset.csv':['review_id','order_id'],
 'olist_products_dataset.csv':['product_id','product_category_name'],
 'olist_sellers_dataset.csv':['seller_id','seller_zip_code_prefix'],
 'product_category_name_translation.csv':['product_category_name'],
}
key_sets={}; composite_sets={}; summaries=[]; columns=[]; samples={}
for path in files:
    name=path.name; keep=set(key_cols.get(name,[])); values={c:set() for c in keep}; comps=set() if name in {'olist_order_items_dataset.csv','olist_order_payments_dataset.csv','olist_order_reviews_dataset.csv'} else None
    if comps is not None: composite_sets[name]=comps
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); headers=reader.fieldnames or []
        if not headers: raise SystemExit(f'No header row found in {name}')
        nulls={c:0 for c in headers}; sample={c:[] for c in headers}; rows=0
        for row in reader:
            rows+=1
            for c in headers:
                value=row.get(c)
                if value is None or value=='': nulls[c]+=1
                elif len(sample[c])<1000: sample[c].append(value)
                if c in values and value not in (None,''): values[c].add(value)
            if comps is not None:
                if name=='olist_order_items_dataset.csv': pair=(row.get('order_id'),row.get('order_item_id'))
                elif name=='olist_order_payments_dataset.csv': pair=(row.get('order_id'),row.get('payment_sequential'))
                else: pair=(row.get('review_id'),row.get('order_id'))
                comps.add(pair)
    key_sets[name]=values; samples[name]=sample
    summaries.append({'file':name,'rows':rows,'columns':len(headers),'bytes':path.stat().st_size})
    for c in headers:
        vals=sample[c]
        dtype='string'
        if vals:
            if all(re.fullmatch(r'[+-]?\d+',v) for v in vals): dtype='integer-like text'
            elif all(re.fullmatch(r'[+-]?(?:\d+\.?\d*|\.\d+)',v) for v in vals): dtype='numeric-like text'
            elif all(re.match(r'^\d{4}-\d\d-\d\d(?:[ T].*)?$',v) for v in vals): dtype='datetime-like text'
        columns.append({'file':name,'column':c,'observed_sample_type':dtype,'null_count':nulls[c],'null_pct':round(nulls[c]/rows*100,4) if rows else 0,'distinct_non_null_count':len(values[c]) if c in values else 'not counted'})

# Validated candidate key checks at the table's expected grain.
checks=[]
def check(file,label,distinct,total): checks.append({'file':file,'candidate_key':label,'row_count':total,'distinct_key_count':distinct,'unique':distinct==total})
for n,col in [('olist_orders_dataset.csv','order_id'),('olist_customers_dataset.csv','customer_id'),('olist_products_dataset.csv','product_id'),('olist_sellers_dataset.csv','seller_id')]:
 total=next(x['rows'] for x in summaries if x['file']==n); check(n,col,len(key_sets[n][col]),total)
for n in ['olist_order_items_dataset.csv','olist_order_payments_dataset.csv','olist_order_reviews_dataset.csv']:
 total=next(x['rows'] for x in summaries if x['file']==n)
 label={'olist_order_items_dataset.csv':'(order_id, order_item_id)','olist_order_payments_dataset.csv':'(order_id, payment_sequential)','olist_order_reviews_dataset.csv':'(review_id, order_id)'}[n]
 check(n,label,len(composite_sets[n]),total)
# Relationship coverage at distinct child-key level.
relations=[('orders.customer_id','olist_orders_dataset.csv','customer_id','olist_customers_dataset.csv','customer_id'),('order_items.order_id','olist_order_items_dataset.csv','order_id','olist_orders_dataset.csv','order_id'),('order_items.product_id','olist_order_items_dataset.csv','product_id','olist_products_dataset.csv','product_id'),('order_items.seller_id','olist_order_items_dataset.csv','seller_id','olist_sellers_dataset.csv','seller_id'),('payments.order_id','olist_order_payments_dataset.csv','order_id','olist_orders_dataset.csv','order_id'),('reviews.order_id','olist_order_reviews_dataset.csv','order_id','olist_orders_dataset.csv','order_id'),('products.category','olist_products_dataset.csv','product_category_name','product_category_name_translation.csv','product_category_name')]
coverage=[]
for label,child,cc,parent,pc in relations:
    cs=key_sets[child].get(cc,set()); ps=key_sets[parent].get(pc,set()); missing=cs-ps
    coverage.append({'relationship':label,'distinct_child_values':len(cs),'matched_parent_values':len(cs&ps),'unmatched_child_values':len(missing),'coverage_pct':round(100*len(cs&ps)/len(cs),3) if cs else None})
profile={'files':summaries,'candidate_key_checks':checks,'relationship_coverage':coverage}
(OUT/'dataset_profile.json').write_text(json.dumps(profile,indent=2))
with (DOC/'data_dictionary.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=columns[0].keys()); w.writeheader(); w.writerows(columns)
with (OUT/'dataset_inventory.md').open('w',encoding='utf-8') as f:
    f.write('# Dataset inventory — measured from provided CSVs\n\n| File | Rows | Columns | Bytes |\n|---|---:|---:|---:|\n')
    for x in summaries: f.write(f"| `{x['file']}` | {x['rows']:,} | {x['columns']} | {x['bytes']:,} |\n")
    f.write('\n## Candidate key checks\n\n| File | Candidate key | Rows | Distinct keys | Unique? |\n|---|---|---:|---:|---|\n')
    for x in checks: f.write(f"| `{x['file']}` | `{x['candidate_key']}` | {x['row_count']:,} | {x['distinct_key_count']:,} | {x['unique']} |\n")
    f.write('\n## Distinct-key relationship coverage\n\n| Relationship | Child distinct values | Matched | Unmatched | Coverage |\n|---|---:|---:|---:|---:|\n')
    for x in coverage: f.write(f"| `{x['relationship']}` | {x['distinct_child_values']:,} | {x['matched_parent_values']:,} | {x['unmatched_child_values']:,} | {x['coverage_pct']}% |\n")
    f.write('\nColumn-level sample types and null counts: `../documentation/data_dictionary.csv`. Types are inferred from up to 1,000 non-null values per column.\n')
print('FILES')
for x in summaries: print(f"{x['file']}: {x['rows']:,} rows x {x['columns']} columns")
print('\nKEYS')
for x in checks: print(x)
print('\nRELATIONSHIPS')
for x in coverage: print(x)
