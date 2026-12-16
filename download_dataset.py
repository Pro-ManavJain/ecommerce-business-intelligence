"""Download the original Olist Kaggle dataset into data/raw/ (requires Kaggle API access)."""
from pathlib import Path
import subprocess, sys
ROOT=Path(__file__).resolve().parent
DEST=ROOT/'data'/'raw'; DEST.mkdir(parents=True,exist_ok=True)
cmd=[sys.executable,'-m','kaggle','datasets','download','-d','olistbr/brazilian-ecommerce','-p',str(DEST),'--unzip']
print('Downloading original Kaggle dataset. Configure Kaggle API credentials first.')
raise SystemExit(subprocess.call(cmd))
