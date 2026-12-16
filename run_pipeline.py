"""Run the Python workflow from the project folder with one command."""
from pathlib import Path
import importlib.util
import subprocess
import sys
import os

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
ARCHIVE = ROOT / "data" / "source_archive.zip"
CACHE = ROOT / ".cache"
(CACHE / "matplotlib").mkdir(parents=True, exist_ok=True)
(CACHE / "fontconfig").mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(CACHE / "matplotlib")
os.environ["XDG_CACHE_HOME"] = str(CACHE)

if not list(RAW.glob("*.csv")):
    if not ARCHIVE.exists():
        raise SystemExit(
            "No source CSV files found. Restore data/source_archive.zip or run "
            "download_dataset.py after configuring Kaggle API access."
        )
    print("Extracting the bundled Olist archive...", flush=True)
    subprocess.run([sys.executable, str(ROOT / "prepare_dataset.py")], check=True, cwd=ROOT)

required = ["pandas", "numpy", "matplotlib", "seaborn", "openpyxl"]
missing = [name for name in required if importlib.util.find_spec(name) is None]
if missing:
    raise SystemExit(
        "Missing packages: " + ", ".join(missing) +
        "\nRun run_project.command to install requirements automatically, or use "
        "python -m pip install -r requirements.txt."
    )

profile_report = ROOT / "reports" / "dataset_profile.json"
raw_files = list(RAW.glob("*.csv"))
refresh_profile = (not profile_report.exists()) or any(
    csv_file.stat().st_mtime > profile_report.stat().st_mtime for csv_file in raw_files
)
stages = (["profile_dataset.py"] if refresh_profile else []) + ["clean_data.py", "validate_data.py", "eda_analysis.py", "build_excel.py"]
for script in stages:
    print(f"\n=== {script} ===", flush=True)
    subprocess.run([sys.executable, str(ROOT / script)], check=True, cwd=ROOT)

print("\nPython workflow completed.")
print("Reports: reports/")
print("Charts and analysis tables: reports/analysis/")
print("Excel workbook: excel/ecommerce_analysis.xlsx")
