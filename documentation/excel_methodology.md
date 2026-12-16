# Excel reporting workbook

## Workbook

Open `excel/ecommerce_analysis.xlsx` in Microsoft Excel. The workbook contains nine sheets:

- **Dashboard**: headline KPIs and monthly revenue/category charts.
- **Monthly Sales**: formula-backed monthly merchandise revenue, delivered orders, AOV, and consecutive-month revenue change.
- **Category Sales**: category translation with XLOOKUP and delivered merchandise totals.
- **Customer Summary**: delivered-order frequency distribution and the four RFM groups.
- **Seller Summary**: top 15 sellers by delivered merchandise value, with seller attributes looked up from the aggregate source.
- **Operations & Payments**: delivery performance by customer state, payment method shares, and credit-card installment distribution.
- **Formula Guide**: workbook examples for SUMIFS, COUNTIFS, IF, nested IF, XLOOKUP, VLOOKUP, and IFERROR.
- **Build**: central KPI formulas and definitions.
- **Data**: compact aggregate inputs only. It contains no row-level orders or customer IDs.

## Metric definitions

- **Merchandise revenue**: sum of item prices from delivered orders. Freight is excluded.
- **Delivered orders**: distinct delivered order count. Multi-item orders count once.
- **AOV**: merchandise revenue divided by delivered orders.
- **Repeat delivered customer**: customer with at least two delivered orders in this dataset.
- **Late delivery**: delivered to the customer after the order's estimated delivery timestamp, among rows with both timestamps.
- **Payment value**: sum of recorded payment values across all order statuses. It is not interchangeable with delivered merchandise revenue.
- **RFM**: calculated on unique delivered customers using the project's documented recency, frequency, and merchandise-value definitions; segments are descriptive, not predictive.

## Formula and report logic

- `SUMIFS` aggregates delivered revenue and order counts from the compact source tables.
- `COUNTIFS` counts sellers meeting the workbook's explicit 10-order threshold.
- `XLOOKUP` translates Portuguese source category names using exact-match lookup. Untranslated keys remain visible as `Untranslated`.
- `VLOOKUP` retrieves exact-match seller attributes and central KPI values.
- `IF` compares state delivery rates with the observed overall rate and groups installment counts.
- `IFERROR` returns `n.a.` for undefined ratios such as division by zero.
- Tables have filter buttons. Three standard Excel charts are linked to the formula-backed report summaries.

Monthly revenue change is intentionally shown only when the prior record is the immediately preceding calendar month and the prior revenue is nonzero. The dataset begins with sparse months, so early percentage changes are volatile and should not be read as a stable growth rate.

## Refresh / rebuild inputs

The inputs in `excel/ecommerce_analysis.xlsx` were exported from the PostgreSQL aggregates. To regenerate these compact input CSVs from the database, run `sql/export_excel_inputs.sql` from the repository root with `psql` connected to the project database. The aggregate outputs are stored under `reports/analysis/`. Rebuild or refresh the workbook formulas/charts after replacing these source aggregates.

## Pivot table status

This workbook currently uses formula-backed, filterable summary tables and standard charts. It does **not** contain native Excel PivotTables or PivotCharts. The workbook export path used for this build does not reliably preserve native PivotTable objects, so the report does not claim that feature. Native PivotTables remain a project requirement to complete in Excel Desktop if strict PivotTable delivery is required.

## Validation

The workbook's formula error scan found no formula errors. Headline measures reconcile with Python and PostgreSQL in `reports/sql_python_reconciliation.md`. Style and formula checks were run on the exported XLSX. The workbook has been visually reviewed using the dashboard, monthly, customer, and operations previews.
