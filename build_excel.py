"""Build a compact reporting workbook; detailed row-level CSVs stay in reports/analysis."""
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT / "reports" / "analysis"
OUTPUT = ROOT / "excel" / "ecommerce_analysis.xlsx"
OUTPUT.parent.mkdir(exist_ok=True)
required = ["summary_metrics.csv", "monthly_sales.csv", "category_performance.csv", "customer_order_frequency.csv"]
missing = [name for name in required if not (ANALYSIS / name).exists()]
if missing:
    raise SystemExit("Run python analyze.py first. Missing: " + ", ".join(missing))

metrics = pd.read_csv(ANALYSIS / "summary_metrics.csv", index_col=0).reset_index()
metrics.columns = ["Metric", "Value"]
monthly = pd.read_csv(ANALYSIS / "monthly_sales.csv")
categories = pd.read_csv(ANALYSIS / "category_performance.csv")
frequency_raw = pd.read_csv(ANALYSIS / "customer_order_frequency.csv")
frequency = (frequency_raw.groupby("order_count", as_index=False)
             .agg(customers=("customer_unique_id", "count"))
             .sort_values("order_count"))

with pd.ExcelWriter(OUTPUT, engine="openpyxl") as writer:
    metrics.to_excel(writer, sheet_name="Executive KPIs", index=False)
    monthly.to_excel(writer, sheet_name="Monthly Sales", index=False)
    categories.to_excel(writer, sheet_name="Category Performance", index=False)
    frequency.to_excel(writer, sheet_name="Customer Frequency", index=False)

wb = load_workbook(OUTPUT)
header_fill = PatternFill("solid", fgColor="17365D")
for ws in wb.worksheets:
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    for column_cells in ws.columns:
        width = min(max(max(len(str(c.value or "")) for c in column_cells) + 2, 12), 38)
        ws.column_dimensions[get_column_letter(column_cells[0].column)].width = width

ws = wb["Executive KPIs"]
for row in range(2, ws.max_row + 1):
    metric = str(ws.cell(row, 1).value)
    if "revenue" in metric or "aov" in metric:
        ws.cell(row, 2).number_format = '"R$" #,##0.00'
    elif "pct" in metric:
        ws.cell(row, 2).number_format = '0.00"%"'
    else:
        ws.cell(row, 2).number_format = '#,##0.00'

ws = wb["Monthly Sales"]
chart = LineChart(); chart.title = "Monthly merchandise revenue"; chart.y_axis.title = "Revenue (R$)"; chart.x_axis.title = "Month"
chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=ws.max_row), titles_from_data=True)
chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)); chart.height = 8; chart.width = 16
ws.add_chart(chart, "E2")

ws = wb["Category Performance"]
chart = BarChart(); chart.type = "bar"; chart.title = "Top 15 categories by item revenue"; chart.x_axis.title = "Revenue (R$)"; chart.y_axis.title = "Category"
end = min(ws.max_row, 16)
chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=end), titles_from_data=True)
chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=end)); chart.height = 10; chart.width = 18
ws.add_chart(chart, "E2")
wb.save(OUTPUT)
print(f"Created {OUTPUT}")
print("Workbook contains compact KPI, monthly, category and customer-frequency reports with charts.")
