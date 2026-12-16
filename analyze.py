"""Run verified-grain descriptive analyses and save tables/charts from cleaned CSVs."""
from pathlib import Path
import pandas as pd, numpy as np, matplotlib.pyplot as plt, seaborn as sns
ROOT=Path(__file__).resolve().parent; D=ROOT/'data'/'processed'; O=ROOT/'reports'/'analysis'; O.mkdir(parents=True,exist_ok=True)
def load(name): return pd.read_csv(D/name,low_memory=False)
orders=load('olist_orders_dataset.csv'); items=load('olist_order_items_dataset.csv'); customers=load('olist_customers_dataset.csv'); products=load('olist_products_dataset.csv'); payments=load('olist_order_payments_dataset.csv'); reviews=load('olist_order_reviews_dataset.csv')
orders['order_purchase_timestamp']=pd.to_datetime(orders['order_purchase_timestamp'],errors='coerce',utc=True)
# Revenue here means merchandise item price, excluding freight. Item grain is retained for category/product analysis.
monthly=items.merge(orders[['order_id','order_purchase_timestamp','order_status']],on='order_id',how='left',validate='many_to_one')
monthly=monthly[monthly.order_status.eq('delivered')].copy(); monthly['month']=monthly.order_purchase_timestamp.dt.strftime('%Y-%m')
rev=monthly.groupby('month',dropna=False).agg(revenue=('price','sum'),orders=('order_id','nunique')).reset_index()
rev.to_csv(O/'monthly_sales.csv',index=False)
cat=monthly.merge(products[['product_id','product_category_name']],on='product_id',how='left',validate='many_to_one').groupby('product_category_name',dropna=False).agg(revenue=('price','sum'),units=('order_item_id','count')).sort_values('revenue',ascending=False).reset_index(); cat.to_csv(O/'category_performance.csv',index=False)
# customer id in this source is an order-level customer key; repeat analysis is observational on this key.
cs=orders.merge(customers[['customer_id','customer_unique_id']],on='customer_id',how='left',validate='many_to_one')
repeat=cs.groupby('customer_unique_id',dropna=False).agg(order_count=('order_id','nunique')).reset_index(); repeat.to_csv(O/'customer_order_frequency.csv',index=False)
# Payment table is aggregated before order-level use to prevent fan-out.
pay=payments.groupby('order_id',as_index=False).agg(payment_value=('payment_value','sum'),payment_rows=('payment_value','size'))
# Delivery and review summary by order; no joins across separate one-to-many facts.
deliv=orders.copy(); deliv['delivered_at']=pd.to_datetime(deliv.order_delivered_customer_date,errors='coerce',utc=True); deliv['estimated_at']=pd.to_datetime(deliv.order_estimated_delivery_date,errors='coerce',utc=True); deliv['delivery_days']=(deliv.delivered_at-deliv.order_purchase_timestamp).dt.total_seconds()/86400; deliv['late']=deliv.delivered_at.gt(deliv.estimated_at); deliv.to_csv(O/'order_delivery_metrics.csv',index=False)
revscore=reviews.groupby('order_id',as_index=False).agg(review_score=('review_score','mean'),review_rows=('review_score','size'))
# Tables and chart data are generated from source values; no results are hard-coded.
fig,ax=plt.subplots(figsize=(11,5)); ax.plot(rev.month,rev.revenue,marker='o'); ax.set(title='Monthly merchandise revenue — delivered orders',xlabel='Purchase month',ylabel='Item price sum'); ax.tick_params(axis='x',rotation=60); fig.tight_layout(); fig.savefig(O/'monthly_revenue.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(10,7)); top=cat.head(15).sort_values('revenue'); ax.barh(top.product_category_name.fillna('(missing)'),top.revenue); ax.set(title='Top 15 categories by item price',xlabel='Item price sum'); fig.tight_layout(); fig.savefig(O/'category_revenue.png',dpi=160); plt.close(fig)
summary={'delivered_order_count':int(monthly.order_id.nunique()),'merchandise_revenue_item_price_sum':float(monthly.price.sum()),'aov_item_price_per_delivered_order':float(monthly.groupby('order_id').price.sum().mean()),'customers_in_source_order_table':int(cs.customer_unique_id.nunique()),'repeat_customer_keys_ge_2_orders':int((repeat.order_count>=2).sum()),'mean_delivery_days':float(deliv.delivery_days.mean()),'late_delivered_order_pct':float(deliv.loc[deliv.delivered_at.notna(),'late'].mean()*100)}
pd.Series(summary,name='value').to_csv(O/'summary_metrics.csv'); print(pd.Series(summary).to_string()); print('Generated report tables and charts in reports/analysis/')
