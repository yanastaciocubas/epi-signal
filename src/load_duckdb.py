"""
load_duckdb.py

Loads every extracted CSV/TXT file into a local DuckDB database as a raw
staging table (one table per source file), plus a load_log table that
tracks what was loaded, row/column counts, and when.

This is the raw layer: columns land as DuckDB's CSV sniffer infers them,
no cleaning or renaming yet. That comes next, once we can see the actual
column names and decide on a proper schema instead of guessing at one.

Usage:
    python src/load_duckdb.py
"""

import re
from datetime import datetime, timezone
from pathlib import Path

import duckdb

EXTRACT_DIR = Path(__file__).resolve().parent.parent / "data" / "extracted"
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "epi_signal.duckdb"


def slugify(filename: str) -> str:
    """Turn a source filename into a safe DuckDB table name."""
    stem = Path(filename).stem
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", stem).strip("_").lower()
    return f"raw_{slug}"


def find_data_files() -> list[Path]:
    files = [
        p for p in EXTRACT_DIR.rglob("*")
        if p.suffix.lower() in (".csv", ".txt") and p.is_file()
    ]
    if not files:
        raise FileNotFoundError(
            f"No CSV/TXT files found in {EXTRACT_DIR}. Run src/explore.py first."
        )
    return files


def ensure_load_log(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE TABLE IF NOT EXISTS load_log (
            table_name   VARCHAR,
            source_file  VARCHAR,
            row_count    BIGINT,
            column_count INTEGER,
            loaded_at    TIMESTAMP
        )
    """)


def load_file(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    table_name = slugify(file_path.name)
    print(f"\nLoading {file_path.name} -> {table_name}")

    # sample_size=-1 scans the whole file for type inference instead of
    # just the first chunk, worth the extra time on a 27 MB file to avoid
    # DuckDB guessing VARCHAR for a column that's numeric everywhere except
    # a stray row near the end. ignore_errors skips malformed rows rather
    # than failing the whole load, common with government CSV exports.
    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT * FROM read_csv_auto(?, sample_size=-1, ignore_errors=true)
        """,
        [str(file_path)],
    )

    row_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    col_count = len(con.execute(f"SELECT * FROM {table_name} LIMIT 0").description)

    con.execute(
        "INSERT INTO load_log VALUES (?, ?, ?, ?, ?)",
        [table_name, str(file_path), row_count, col_count, datetime.now(timezone.utc)],
    )
    print(f"  {row_count:,} rows, {col_count} columns")


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    ensure_load_log(con)

    for file_path in find_data_files():
        load_file(con, file_path)

    print(f"\nDatabase: {DB_PATH}")
    print("Tables:")
    for (name,) in con.execute("SHOW TABLES").fetchall():
        print(f"  {name}")
    print("\nRun this next to see the actual schema DuckDB inferred:")
    print("  duckdb data/epi_signal.duckdb -c \"DESCRIBE raw_<table_name>;\"")

    con.close()


if __name__ == "__main__":
    main()
