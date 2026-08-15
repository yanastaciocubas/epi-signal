"""
explore.py

Unzips whatever ingest.py downloaded into data/raw and previews it: file
list, delimiter, encoding, column headers, and a few sample rows. Run this
before writing any DuckDB loading logic, government CSVs from this portal
are inconsistent about delimiter (comma vs semicolon) and encoding
(latin-1 is common), and this catches that early.

Usage:
    python src/explore.py
"""

import csv
import zipfile
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
EXTRACT_DIR = Path(__file__).resolve().parent.parent / "data" / "extracted"
EXTRACT_DIR.mkdir(parents=True, exist_ok=True)


def find_zip() -> Path:
    zips = list(RAW_DIR.glob("*.zip"))
    if not zips:
        raise FileNotFoundError("No zip file in data/raw. Run src/ingest.py first.")
    return zips[0]


def extract(zip_path: Path) -> list[Path]:
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(EXTRACT_DIR)
        return [EXTRACT_DIR / name for name in zf.namelist() if not name.endswith("/")]


def peek(file_path: Path, n_rows: int = 5) -> None:
    print(f"\n--- {file_path.name} ({file_path.stat().st_size / 1024:.1f} KB) ---")
    if file_path.suffix.lower() not in (".csv", ".txt"):
        print("  not a delimited text file, skipping preview")
        return

    # Government exports on this portal are frequently latin-1, not utf-8.
    for encoding in ("utf-8", "latin-1"):
        try:
            with open(file_path, encoding=encoding, newline="") as f:
                sample = f.read(4096)
            break
        except UnicodeDecodeError:
            continue
    else:
        print("  could not decode with utf-8 or latin-1")
        return

    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","

    with open(file_path, encoding=encoding, newline="") as f:
        reader = csv.reader(f, delimiter=delimiter)
        header = next(reader)
        print(f"  encoding: {encoding}  delimiter: {delimiter!r}")
        print(f"  columns ({len(header)}): {header}")
        for i, row in enumerate(reader):
            if i >= n_rows:
                break
            print(f"  row {i}: {row}")


def main() -> None:
    zip_path = find_zip()
    print(f"Extracting {zip_path.name} ...")
    extracted = extract(zip_path)
    print(f"Extracted {len(extracted)} file(s):")
    for f in extracted:
        print(f"  {f.relative_to(EXTRACT_DIR)}")

    for f in extracted:
        if f.is_file():
            peek(f)


if __name__ == "__main__":
    main()
