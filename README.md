# E-Commerce Business Intelligence & Customer Analytics Platform

A portfolio project analyzing the Olist Brazilian E-Commerce Public Dataset with Python, PostgreSQL, Excel, and Power BI. Python profiling, cleaning, validation, EDA, Excel generation, PostgreSQL import, and SQL-to-Python reconciliation run locally. Power BI and final management recommendations remain in progress.

## Business problem

Build a reliable view of marketplace sales, customer behavior, products, sellers, payments, delivery, and satisfaction. The analysis uses explicit data grains and aggregates one-to-many order facts before combining them to avoid double counting.

## Dataset

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

The dataset contains nine related CSV files. Raw and processed data are intentionally excluded from Git. Download the dataset from Kaggle, extract the CSVs into `data/raw/`, or use the local `data/source_archive.zip` if you already have it. Keep Kaggle credentials outside the repository.

## Run on macOS

Double-click `run_project.command`. It creates the virtual environment if needed, installs missing Python packages, extracts the local archive when necessary, runs the Python workflow, and opens the chart folder when the OS allows it.

Or run from Terminal:

```bash
cd ~/Documents/ecommerce-business-intelligence
source .venv/bin/activate
python run_pipeline.py
```

For a fresh setup, create the environment and install the dependencies first:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Current Python outputs

- `reports/dataset_inventory.md` and `reports/dataset_profile.json` — measured table inventory, candidate key checks, and relationship coverage.
- `reports/data_quality_report.md` and `.json` — cleaning actions, row counts, missingness, timestamp parsing, and documented geolocation duplicate handling.
- `reports/validation_report.md` and `.json` — candidate key, reference, domain, numeric range, postal prefix, timestamp chronology, and category coverage checks.
- `reports/eda_key_findings.md` — measured EDA summary, interpretation, assumptions, and limits.
- `reports/analysis/` — aggregated EDA tables and 21 visualizations across sales, customers, products, sellers, delivery, satisfaction, and payments.
- `excel/ecommerce_analysis.xlsx` — nine-sheet formula-backed report with KPI build, monthly sales, category performance, customer purchase frequency/RFM, seller ranking, delivery, payments, three standard charts, and formula guide. It uses compact aggregates and includes no row-level customer/order data.
- `documentation/excel_methodology.md` — workbook contents, measure definitions, formula logic, refresh instructions, and validation notes.
- `sql/export_excel_inputs.sql` — exports compact PostgreSQL summaries used by the Excel workbook.
- `sql/schema.sql`, `sql/data_import.sql`, and `sql/business_analysis_queries.sql` — relational schema, `\copy` import, and 35 documented business queries.
- `documentation/sql_query_guide.md` — SQL definitions, setup instructions, query catalog, and interpretation guide.
- `reconcile_sql.py` and `reports/sql_python_reconciliation.md` — rerun the query collection, compare imported row counts, headline KPIs, and RFM segment counts with Python.

Run the EDA directly with `python eda_analysis.py`; it uses only the processed tables in `data/processed/`. The notebook `notebooks/03_exploratory_data_analysis.ipynb` explains the questions, definitions, methods, interpretations, common mistakes, and interview topics.

For PostgreSQL setup and query execution on macOS, follow `documentation/sql_query_guide.md`. Run `python reconcile_sql.py` to rerun all 35 queries and regenerate the SQL-to-Python reconciliation report.

Current revenue definition: merchandise item `price` summed for delivered orders, excluding freight. Payment value is analyzed separately. Findings are descriptive and do not establish causation or profitability.

## Project structure

- `data/raw/` — local original CSVs (ignored by Git)
- `data/processed/` — local processed CSVs (ignored by Git)
- `notebooks/` — guided analysis notebooks
- `sql/` — PostgreSQL schema, import notes, and business queries
- `reports/` — profiling, data quality, analysis outputs, and report drafts
- `documentation/` — data dictionary, relationships, methods, and Power BI model notes
- `excel/` — generated workbook
- `powerbi/` — dashboard assets and guidance

## Remaining work

Remaining work: create native Excel PivotTables/PivotCharts if strict native pivot objects are required, build the five-page Power BI report, and write evidence-backed business recommendations. The current Excel workbook uses filterable formula-backed summaries and standard charts; this distinction is documented. Power BI Desktop requires Windows; dashboard authoring needs a Windows machine or virtual machine.
