# Management findings and recommendations

## Scope and definitions

This analysis describes the Olist historical dataset through 2018-08-29. Merchandise revenue is the delivered order-item `price` total and excludes freight. Payment value is a separate measure covering recorded payment rows across order statuses. Customer metrics identify people with `customer_unique_id`. Review comparisons first average review rows within each order, then join once to the delivered order record. The analysis is descriptive and does not establish causation or forecast current performance.

Reproduce the calculations with `python build_business_insights.py`. Machine-readable outputs are in `reports/business_insight_metrics.json` and `reports/seller_delivery_scorecard_50plus.csv`.

## Executive view

The source contains BRL 13,221,498.11 in delivered merchandise across 96,478 orders. A delivered order averaged BRL 137.04 in item value. Repeat purchasing is uncommon in the observed window: 2,801 of 93,358 identified customers placed at least two delivered orders (3.00%). Delivery also deserves attention. Orders marked late represent 8.11% of delivered orders, and late orders with reviews averaged 2.57 versus 4.29 for reviewed orders delivered on time or early. That relationship does not prove that lateness caused the lower ratings.

## Observed facts, interpretation, and proposed action

### 1. Measure and test customer retention

**Observed fact:** 90,557 customers (97.00%) have one delivered order in the source window. There are 2,801 repeat delivered customers (3.00%). RFM assigns 46,593 customers to “Needs reactivation,” 46,537 to “Recent / low-frequency,” 142 to “Loyal / high-frequency,” and 86 to “At risk / previously frequent.” These are descriptive segments based on the project's historical recency, frequency, and merchandise definitions.

**Interpretation:** The dataset shows that single-order customers dominate this historical sample. It does not show whether a campaign could change purchase behavior, whether customers purchased outside Olist, or the profitability of repeat purchases.

**Proposed action:** Run a measured post-purchase retention test with a randomized holdout. Define the eligible customer once by `customer_unique_id`; compare second delivered purchase rates at 30, 60, and 90 days; track item margin and contact cost before scaling. Report mature cohorts separately so customers near the data cutoff do not appear to have had a full observation period.

### 2. Investigate late delivery with customer feedback

**Observed fact:** 7,826 of 96,478 delivered orders were later than their estimated delivery date (8.11%). Valid purchase-to-delivery time averaged 12.56 days. Among reviewed orders, late deliveries averaged 2.57/5 (7,661 reviewed late orders); on-time or early deliveries averaged 4.29/5 (88,171 reviewed orders). Reviews of 1 or 2 represented 53.99% of reviewed late orders versus 9.19% of reviewed on-time or early orders.

**Interpretation:** Late delivery and weaker review outcomes occur together in this dataset. The comparison is observational. Product quality, order complexity, location, carrier, seller handling, and customer expectations could also affect reviews.

**Proposed action:** Diagnose the delivery promise and handoff by customer state, carrier, seller, and order date before changing service policy. Start with the states with high measured late rates and adequate order counts, then validate the underlying lanes and order-level causes. Track late rate, transit days, and review score together during any pilot.

### 3. Prioritize logistics checks by rate and order volume

**Observed fact:** Among states with at least 100 delivered orders, AL had a 23.93% late rate (397 orders), MA 19.67% (717), PI 15.97% (476), CE 15.32% (1,279), and SE 15.22% (335). RJ had a 13.47% late rate across 12,350 delivered orders. SP generated BRL 5,067,633.16 in delivered merchandise, the highest state total, but state revenue is not normalized for population or market size.

**Interpretation:** The highest late percentages and the largest late-order workload are different prioritization lenses. Small state counts can move rates more sharply. RJ combines a higher-than-overall late rate with substantial order volume; AL leads the rate list but has a smaller base.

**Proposed action:** Maintain a two-part logistics queue: investigate high-rate states such as AL and MA with local lane samples, and manage high-volume states such as RJ by absolute late-order workload. Use sample size and confidence intervals when ranking smaller regions.

### 4. Review seller delivery exceptions before assigning accountability

**Observed fact:** In orders with exactly one distinct seller, the scorecard covers 95,203 delivered orders. Among 415 sellers with at least 50 such orders, the largest observed seller late rates exceed the overall 8.11% order late rate. One seller had a 23.20% late rate across 388 qualifying delivered orders. The full ranked list is in `reports/seller_delivery_scorecard_50plus.csv`.

**Interpretation:** Single-seller orders allow a clearer seller-level comparison, but a seller rate alone does not establish seller fault. Carrier transit, destination mix, products, and seasonality may explain the result. Multi-seller orders are excluded from this seller-level rate to avoid ambiguous attribution.

**Proposed action:** Review the high-rate sellers with their order lanes, shipping-limit dates, carrier handoffs, and product mix. Contact or change seller terms only after confirming the seller-controlled step that failed. Keep the 50-order cutoff visible and review seller counts with each rate.

### 5. Use category demand with margin and availability evidence

**Observed fact:** The five largest delivered merchandise categories account for 39.83% of category merchandise value. Health and beauty leads at BRL 1,233,131.72; watches and gifts contributes BRL 1,166,176.98; bed, bath, and table contributes BRL 1,023,434.76. The three smallest measured categories each have under BRL 1,000 merchandise value, but category counts differ in product breadth and demand.

**Interpretation:** Merchandise value identifies sales concentration, not category profitability. Low observed revenue can reflect low availability, fewer products, niche demand, or other factors not measured here.

**Proposed action:** Compare item margin, stock availability, conversion, and cancellations before changing assortment or promotions. Use the leading categories to test complementary recommendations, measuring incremental contribution against a control group.

### 6. Treat payment data as checkout mix, not revenue

**Observed fact:** Credit card represents 78.34% of recorded payment value. The dataset includes multiple payment rows or types for some orders; the total recorded payment value (BRL 16,008,872.12) differs from delivered merchandise value (BRL 13,221,498.11) because these measures have different grains and populations.

**Interpretation:** This dataset describes recorded tender mix. It does not identify payment fees, failed authorization attempts, current checkout preference, or payment profitability.

**Proposed action:** Use payment mix to decide what to monitor in a current checkout dataset. Before testing payment incentives, add fees, authorization outcomes, refunds, and contribution margin.

## Recommendation priority

1. **First:** instrument a retention experiment and define the second-delivered-order outcome.
2. **Next:** diagnose late delivery at state and carrier-lane level, combining late rate with order volume.
3. **Then:** review seller outliers using only clearly attributed single-seller orders and confirm operational responsibility.
4. **Before assortment or payment changes:** add margin, inventory, acquisition, and checkout outcome data.

These actions are proposals for future measurement. The historical dataset supports the baseline observations above, but it does not quantify future revenue gains, savings, or causal effects.

## Limitations

- The source describes historical 2016–2018 marketplace activity and should not be treated as current operating performance.
- The source lacks costs, margin, marketing exposure, inventory availability, carrier identifiers, and experiment assignments.
- Customer cohorts late in the observation window have less time to return. Cohort rates are right-censored.
- Reviews are available only for a subset of delivered orders, and review entries are averaged within order for the comparison.
- State comparisons do not adjust for population, geography, or market size.
- Seller delivery rates use single-seller orders only and do not prove seller responsibility.
- Payment value, merchandise value, orders, items, and reviews have different grains. They must not be directly interchanged.
