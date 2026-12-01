
import sqlite3
from pathlib import Path
import pyarrow.parquet as pq

DB = Path("retail_365d.db")
EXPORT_DIR = Path("parquet_export")

conn = sqlite3.connect(DB)

tables = [
    row[0]
    for row in conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' ORDER BY name"
    )
]

failed = False

for table in tables:
    folder = EXPORT_DIR / table
    files = sorted(folder.glob("part-*.parquet"))

    if not files:
        print(f"FAIL {table}: no Parquet files")
        failed = True
        continue

    parquet_rows = 0

    try:
        for file in files:
            parquet_rows += pq.ParquetFile(file).metadata.num_rows

        source_rows = conn.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]

        status = "PASS" if parquet_rows == source_rows else "FAIL"

        print(
            f"{status} {table}: "
            f"SQLite={source_rows:,}, "
            f"Parquet={parquet_rows:,}, "
            f"files={len(files)}"
        )

        if parquet_rows != source_rows:
            failed = True

    except Exception as exc:
        print(f"FAIL {table}: {exc}")
        failed = True

conn.close()

print("\nRESULT:", "FAILED" if failed else "ALL TABLES VERIFIED")
