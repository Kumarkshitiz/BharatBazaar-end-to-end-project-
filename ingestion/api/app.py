
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query

app = FastAPI(title="Bharat Bazaar Mock API", version="1.0.0")

DB_PATH = Path(os.getenv("RETAIL_DB_PATH", "retail_365d.db"))
API_KEY = os.getenv("RETAIL_API_KEY", "")


def get_connection():
    if not DB_PATH.exists():
        raise RuntimeError(f"Database not found: {DB_PATH}")
    con = sqlite3.connect(f"file:{DB_PATH.resolve().as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def authenticate(x_api_key: str | None):
    if not API_KEY:
        raise HTTPException(500, "API key is not configured")
    if x_api_key != API_KEY:
        raise HTTPException(401, "Invalid or missing API key")


@app.get("/health")
def health():
    return {"status": "ok", "service": "bharat-bazaar-api"}


@app.get("/api/v1/metadata")
def metadata(x_api_key: str | None = Header(default=None)):
    authenticate(x_api_key)
    return {
        "source": "bharat_bazaar",
        "schema_version": "1.0",
        "entities": ["orders", "customers", "returns"],
        "timestamp_format": "UTC ISO-8601"
    }


@app.get("/api/v1/{entity}")
def get_records(
    entity: str,
    updated_since: str | None = None,
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    x_api_key: str | None = Header(default=None),
):
    authenticate(x_api_key)

    allowed = {"orders", "customers", "returns"}
    if entity not in allowed:
        raise HTTPException(404, "Unsupported entity")

    # Initial version: inspect each table's schema before enabling
    # incremental filtering. Not every table necessarily has updated_at.
    with get_connection() as con:
        columns = {
            row["name"]
            for row in con.execute(f'PRAGMA table_info("{entity}")')
        }

        if updated_since and "updated_at" not in columns:
            raise HTTPException(
                400,
                f"{entity} has no updated_at column; incremental filtering "
                "requires a defined change-tracking strategy"
            )

        sql = f'SELECT * FROM "{entity}"'
        params = []

        if updated_since:
            sql += ' WHERE updated_at > ?'
            params.append(updated_since)

        sql += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = con.execute(sql, params).fetchall()

    return {
        "data": [dict(row) for row in rows],
        "limit": limit,
        "offset": offset,
        "next_offset": offset + len(rows) if len(rows) == limit else None,
        "has_more": len(rows) == limit,
        "source": "bharat_bazaar"
    }
