"""Extract the user-provided Olist archive into data/raw safely."""
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parent; ARCHIVE=ROOT/'data'/'source_archive.zip'; DEST=ROOT/'data'/'raw'; DEST.mkdir(parents=True,exist_ok=True)
if not ARCHIVE.exists(): raise SystemExit(f'Missing bundled source archive: {ARCHIVE}')
with ZipFile(ARCHIVE) as z:
    for info in z.infolist():
        p=Path(info.filename)
        if p.is_absolute() or '..' in p.parts or len(p.parts)!=1 or not p.name.lower().endswith('.csv'):
            raise SystemExit(f'Unexpected archive member: {info.filename}')
    z.extractall(DEST)
print(f'Extracted {len(list(DEST.glob("*.csv")))} CSV files into {DEST}')
