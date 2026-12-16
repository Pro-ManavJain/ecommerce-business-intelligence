# Exploratory analysis: measured findings and interpretation

## Definitions and scope

Revenue is the sum of item `price` for delivered orders; freight is excluded. Payment amounts are analyzed separately and are not added to item revenue. Customer counts use `customer_unique_id` because `customer_id` represents the customer record associated with an order in this dataset. RFM and cohort results use delivered orders. Cohort values at the end of the observation window are right-censored.

## Measured summary

- **Revenue Definition:** Sum of order-item price for delivered orders only; excludes freight, payment rows are not used as revenue.
- **Merchandise Revenue Brl:** 13,221,498.11
- **Delivered Orders:** 96,478
- **Average Order Value Brl:** 137.04
- **Unique Delivered Customers:** 93,358
- **Repeat Delivered Customers:** 2,801
- **Repeat Customer Rate Pct:** 3.00
- **Mean Valid Purchase To Delivery Days:** 12.56
- **Late Rate Among Delivered Pct:** 8.11
- **Average Review Score:** 4.09
- **Review Count:** 99,224
- **Payment Value Brl:** 16,008,872.12
- **Visualizations Created:** 21
- **Customer Cutoff Timestamp:** 2018-08-29 15:00:37+00:00

## Evidence-led observations

- Highest merchandise-revenue category in delivered orders: **health_beauty** (BRL 1,233,131.72). This is an observed concentration; it does not establish profitability because product costs and marketing costs are not in the source data.
- The largest customer RFM segment by count is **Needs reactivation** (46,593 unique customers). Segment labels are descriptive quartile-based groupings, not predictive scores.
- The highest-revenue customer state is **SP** (BRL 5,067,633.16). State revenue is not adjusted for population or market size.
- The payment type with highest recorded payment value is **credit_card** (BRL 12,542,084.19). Orders can have multiple payment rows or types.
- Delivery and review comparisons are observational associations. They do not establish that delays caused a review score.

## Limitations

Olist is a historical Brazilian marketplace sample, not a current operating dataset. The source has no product costs, seller costs, customer acquisition costs, or marketing exposure, so gross margin, CLV, and causal campaign impact cannot be calculated. Payment totals and merchandise totals represent different concepts. Small late-period cohorts have less follow-up time.

## Visualizations

See the `eda_*.png` files in this folder. Each chart is generated from processed source data by `eda_analysis.py`.
