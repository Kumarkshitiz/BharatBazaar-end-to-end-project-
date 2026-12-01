
import sqlite3

con = sqlite3.connect("retail_365d.db")

for table in ["orders", "customers", "returns"]:
    print(f"\n--- {table} ---")

    result = con.execute(
        f"SELECT MIN(updated_at), MAX(updated_at) FROM {table}"
    ).fetchone()
    print("Updated-at range:", result)

    nulls = con.execute(
        f"SELECT COUNT(*) FROM {table} WHERE updated_at IS NULL"
    ).fetchone()[0]
    print("Null timestamps:", nulls)

    shared = con.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT updated_at
            FROM {table}
            GROUP BY updated_at
            HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]
    print("Timestamps shared by multiple rows:", shared)

con.close()
