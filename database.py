"""
Lightweight SQLite persistence layer. No ORM — keeps the project easy to read
and deploy anywhere (Render/Railway/HF Spaces all give you a writable disk
for a small SQLite file; for larger scale swap this for Postgres later).
"""
from __future__ import annotations
import sqlite3
import json
import os
from typing import List, Optional
from models import HelpRequest, Helper

DB_PATH = os.environ.get("HELPHUB_DB_PATH", os.path.join(os.path.dirname(__file__), "data", "helphub.db"))


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id TEXT PRIMARY KEY,
            created_at TEXT,
            description TEXT,
            location TEXT,
            name TEXT,
            contact TEXT,
            stay_anonymous INTEGER,
            status TEXT,
            category TEXT,
            category_confidence REAL,
            urgency TEXT,
            urgency_reason TEXT,
            summary TEXT,
            is_possible_emergency INTEGER,
            ai_source TEXT,
            matched_helper_ids TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS helpers (
            id TEXT PRIMARY KEY,
            name TEXT,
            location TEXT,
            contact TEXT,
            categories TEXT,
            notes TEXT,
            blood_type TEXT,
            is_available INTEGER,
            rating REAL,
            completed_matches INTEGER
        )
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

def save_request(req: HelpRequest):
    conn = get_conn()
    conn.execute(
        """INSERT INTO requests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            req.id, req.created_at.isoformat(), req.description, req.location,
            req.name, req.contact, int(req.stay_anonymous), req.status,
            req.category, req.category_confidence, req.urgency, req.urgency_reason,
            req.summary, int(req.is_possible_emergency), req.ai_source,
            json.dumps(req.matched_helper_ids),
        ),
    )
    conn.commit()
    conn.close()


def update_request_matches(request_id: str, helper_ids: List[str], status: str = "matched"):
    conn = get_conn()
    conn.execute(
        "UPDATE requests SET matched_helper_ids=?, status=? WHERE id=?",
        (json.dumps(helper_ids), status, request_id),
    )
    conn.commit()
    conn.close()


def _row_to_request(row) -> HelpRequest:
    return HelpRequest(
        id=row["id"], created_at=row["created_at"], description=row["description"],
        location=row["location"], name=row["name"], contact=row["contact"],
        stay_anonymous=bool(row["stay_anonymous"]), status=row["status"],
        category=row["category"], category_confidence=row["category_confidence"],
        urgency=row["urgency"], urgency_reason=row["urgency_reason"], summary=row["summary"],
        is_possible_emergency=bool(row["is_possible_emergency"]), ai_source=row["ai_source"],
        matched_helper_ids=json.loads(row["matched_helper_ids"] or "[]"),
    )


def list_requests() -> List[HelpRequest]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM requests ORDER BY created_at DESC").fetchall()
    conn.close()
    return [_row_to_request(r) for r in rows]


def get_request(request_id: str) -> Optional[HelpRequest]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
    conn.close()
    return _row_to_request(row) if row else None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def save_helper(h: Helper):
    conn = get_conn()
    conn.execute(
        """INSERT INTO helpers VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            h.id, h.name, h.location, h.contact, json.dumps(h.categories),
            h.notes, h.blood_type, int(h.is_available), h.rating, h.completed_matches,
        ),
    )
    conn.commit()
    conn.close()


def _row_to_helper(row) -> Helper:
    return Helper(
        id=row["id"], name=row["name"], location=row["location"], contact=row["contact"],
        categories=json.loads(row["categories"]), notes=row["notes"], blood_type=row["blood_type"],
        is_available=bool(row["is_available"]), rating=row["rating"],
        completed_matches=row["completed_matches"],
    )


def list_helpers() -> List[Helper]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM helpers").fetchall()
    conn.close()
    return [_row_to_helper(r) for r in rows]


def seed_helpers_if_empty():
    """Populate a handful of demo helpers so matching has something to show."""
    if list_helpers():
        return
    seed_path = os.path.join(os.path.dirname(__file__), "data", "seed_helpers.json")
    if not os.path.exists(seed_path):
        return
    with open(seed_path) as f:
        data = json.load(f)
    for item in data:
        save_helper(Helper(**item))
