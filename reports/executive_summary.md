# Executive summary

## E-Commerce Business Intelligence & Customer Analytics Platform

### What the data shows

Olist's historical marketplace sample contains BRL 13.22 million in delivered merchandise value across 96,478 delivered orders. The average delivered order contains BRL 137.04 in item value, excluding freight. The source covers 2016–2018 and does not represent current performance.

Customer retention is the clearest test opportunity. Of 93,358 identified customers with a delivered order, 2,801 (3.00%) placed at least one additional delivered order in the observed window. This is a descriptive baseline, not a forecast of what a retention campaign could achieve.

Operations deserve focused review. The dataset marks 8.11% of delivered orders as late. Among orders with a review, late orders average 2.57 stars compared with 4.29 for orders delivered on time or early. This is an association, not proof that delay caused the rating difference.

Sales are spread across product categories: the five highest-revenue categories contribute 39.83% of delivered merchandise value. Health and beauty leads at BRL 1.23 million. State sales are concentrated in SP at BRL 5.07 million, but the dataset does not normalize for population or market size.

### Recommended management actions

1. Test post-purchase retention with a randomized holdout and measure second delivered purchase at 30, 60, and 90 days. Add margin and contact cost before deciding whether to scale.
2. Diagnose delivery performance by state and carrier lane. Review both high late rates in states such as AL and MA and the larger order workload in RJ. Track delivery and review measures together.
3. Review seller-level delivery exceptions only after confirming the seller controlled the failed step. The seller screen uses single-seller orders to avoid ambiguous attribution.
4. Add margin, inventory, and conversion data before changing category assortment or promotions.

### What this dataset cannot establish

It contains no product or seller costs, marketing exposure, inventory availability, carrier identity, or experiment assignment. It cannot support margin, customer lifetime value, expected savings, causal campaign impact, or current-market claims. Payment totals are separate from delivered merchandise value.

### Project evidence

The Python and PostgreSQL headline measures reconcile in `reports/sql_python_reconciliation.md`. Recompute management metrics with `python build_business_insights.py`. See `reports/business_insights.md` for definitions, evidence, interpretations, proposed measurement, and limitations.
