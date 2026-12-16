#!/bin/bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

pause_on_error() {
  status=$?
  if [ "$status" -ne 0 ]; then
    echo
    echo "The project stopped with an error (exit code $status). Read the message above."
    read -r -p "Press Return to close this window..." _ || true
  fi
}
trap pause_on_error EXIT

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is required. Install Python 3, then double-click this file again."
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Creating the project's Python environment..."
  python3 -m venv .venv
fi
PYTHON=".venv/bin/python"
mkdir -p "$PROJECT_DIR/.cache/matplotlib" "$PROJECT_DIR/.cache/fontconfig"
export MPLCONFIGDIR="$PROJECT_DIR/.cache/matplotlib"
export XDG_CACHE_HOME="$PROJECT_DIR/.cache"

if ! "$PYTHON" -c "import pandas, numpy, matplotlib, seaborn, openpyxl" >/dev/null 2>&1; then
  echo "Installing project libraries..."
  "$PYTHON" -m pip install --upgrade pip
  "$PYTHON" -m pip install -r requirements.txt
fi

"$PYTHON" run_pipeline.py

echo
echo "Done. Opening the charts folder."
if ! open "$PROJECT_DIR/reports/analysis" 2>/dev/null; then
  echo "Open this folder to view charts: $PROJECT_DIR/reports/analysis"
fi
echo "Excel workbook: $PROJECT_DIR/excel/ecommerce_analysis.xlsx"
