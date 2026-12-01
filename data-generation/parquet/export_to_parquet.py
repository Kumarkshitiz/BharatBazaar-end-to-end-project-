
import sqlite3
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

DB_PATH = Path("retail_365d.db")
OUTPUT_DIR = Path("parquet_export")
CHUNK_SIZE = 100_000


TABLES = [
    "orders",
    "order_lines",
    "customers",
    "products",
    "stores",
    "inventory",
    "returns",
    "warehouses",
    "_dirt_log",
    "_drift_events",
    "_meta",
    "_sim_events",
    "_truth_daily",
    "sqlite_sequence",
]



def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'


def export_table(conn, table_name):
    output = OUTPUT_DIR / table_name
    output.mkdir(parents=True, exist_ok=True)

    # Remove old Parquet parts to prevent duplicate exports.
    for old_file in output.glob("part-*.parquet"):
        old_file.unlink()

    quoted = quote_identifier(table_name)
    expected_rows = conn.execute(
        f"SELECT COUNT(*) FROM {quoted}"
    ).fetchone()[0]

    exported_rows = 0
    part_number = 0

    
    columns = [
        row[1]
        for row in conn.execute(
            f"PRAGMA table_info({quoted})"
        ).fetchall()
            ]

    query = "SELECT " + ", ".join(
    f"CAST({quote_identifier(col)} AS TEXT) "
    f"AS {quote_identifier(col)}"
    for col in columns
    ) + f" FROM {quoted}"


    for chunk in pd.read_sql_query(
        query, conn, chunksize=CHUNK_SIZE
    ):
        arrow_table = pa.Table.from_pandas(
            chunk, preserve_index=False
        )

        output_file = output / (
            f"part-{part_number:05d}.parquet"
        )

        pq.write_table(
            arrow_table,
            output_file,
            compression="snappy",
        )

        exported_rows += len(chunk)
        part_number += 1

        print(
            f"  {table_name}: "
            f"{exported_rows:,}/{expected_rows:,} rows"
        )

    if exported_rows != expected_rows:
        raise RuntimeError(
            f"{table_name}: expected {expected_rows}, "
            f"exported {exported_rows}"
        )

    print(
        f"VERIFIED {table_name}: "
        f"{exported_rows:,} rows, "
        f"{part_number} Parquet files"
    )


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH.resolve()}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(
        f"file:{DB_PATH.resolve().as_posix()}?mode=ro",
        uri=True,
    )

    try:
        available = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table'"
            )
        }

        missing = set(TABLES) - available
        if missing:
            raise RuntimeError(
                f"Missing source tables: {sorted(missing)}"
            )

        for table in TABLES:
            print(f"\nExporting {table}...")
            export_table(conn, table)

    finally:
        conn.close()

    print(f"\nAll exports verified: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
