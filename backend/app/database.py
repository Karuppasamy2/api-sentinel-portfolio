# backend/app/database.py
#
# SQLite persistence layer using Python's built-in sqlite3.

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DB_PATH = os.getenv("SENTINEL_DB_PATH") or str(Path(__file__).parent.parent / "sentinel.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and indexes if they do not exist."""
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scans (
                id               TEXT PRIMARY KEY,
                owner_uid        TEXT NOT NULL DEFAULT 'demo-user',
                name             TEXT NOT NULL,
                created_at       TEXT NOT NULL,
                status           TEXT NOT NULL DEFAULT 'parsed',
                api_title        TEXT,
                api_version      TEXT,
                endpoint_count   INTEGER DEFAULT 0,
                original_spec    TEXT,
                parsed_data      TEXT,
                response_fixture TEXT,
                report           TEXT
            )
            """
        )
        conn.commit()

        existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(scans)")}
        if "response_fixture" not in existing_cols:
            conn.execute("ALTER TABLE scans ADD COLUMN response_fixture TEXT")
            conn.commit()

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_scans_created ON scans(created_at DESC)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_scans_owner ON scans(owner_uid, created_at DESC)"
        )
        conn.commit()
    finally:
        conn.close()


def save_scan(
    name: str,
    original_spec: dict,
    parsed_data: dict,
    response_fixture: Optional[dict] = None,
    owner_uid: str = "demo-user",
) -> str:
    scan_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO scans
                (id, owner_uid, name, created_at, status, api_title, api_version,
                 endpoint_count, original_spec, parsed_data, response_fixture)
            VALUES (?, ?, ?, ?, 'parsed', ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                owner_uid,
                name,
                now,
                parsed_data.get("title", "Unnamed API"),
                parsed_data.get("version", ""),
                parsed_data.get("total_endpoints", 0),
                json.dumps(original_spec),
                json.dumps(parsed_data),
                json.dumps(response_fixture) if response_fixture else None,
            ),
        )
    return scan_id


def get_scan(scan_id: str, owner_uid: Optional[str] = None) -> Optional[dict]:
    with get_conn() as conn:
        if owner_uid is not None:
            row = conn.execute(
                "SELECT * FROM scans WHERE id = ? AND owner_uid = ?",
                (scan_id, owner_uid),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM scans WHERE id = ?",
                (scan_id,),
            ).fetchone()

    if not row:
        return None
    return _deserialise(row)


def save_report(scan_id: str, report: dict, owner_uid: Optional[str] = None) -> None:
    with get_conn() as conn:
        if owner_uid is not None:
            conn.execute(
                "UPDATE scans SET report = ?, status = 'completed' "
                "WHERE id = ? AND owner_uid = ?",
                (json.dumps(report), scan_id, owner_uid),
            )
        else:
            conn.execute(
                "UPDATE scans SET report = ?, status = 'completed' WHERE id = ?",
                (json.dumps(report), scan_id),
            )


def list_scans(limit: int = 50, owner_uid: Optional[str] = None) -> list[dict]:
    with get_conn() as conn:
        if owner_uid is not None:
            rows = conn.execute(
                """
                SELECT id, owner_uid, name, created_at, status, api_title,
                       api_version, endpoint_count
                FROM scans
                WHERE owner_uid = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (owner_uid, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, owner_uid, name, created_at, status, api_title,
                       api_version, endpoint_count
                FROM scans
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    return [dict(r) for r in rows]


def delete_scan(scan_id: str, owner_uid: Optional[str] = None) -> bool:
    with get_conn() as conn:
        if owner_uid is not None:
            cur = conn.execute(
                "DELETE FROM scans WHERE id = ? AND owner_uid = ?",
                (scan_id, owner_uid),
            )
        else:
            cur = conn.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
    return cur.rowcount > 0


def _deserialise(row: sqlite3.Row) -> dict:
    d = dict(row)
    for key in ("original_spec", "parsed_data", "response_fixture", "report"):
        if d.get(key):
            d[key] = json.loads(d[key])
    return d
