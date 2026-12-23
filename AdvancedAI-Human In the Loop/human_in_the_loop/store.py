"""Durable storage. An approval can take days, so nothing important lives only in memory."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submitted_by TEXT NOT NULL,
    complaint TEXT NOT NULL,
    proposed_amount_inr INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'paid')),
    final_amount_inr INTEGER,
    decided_by TEXT
);
CREATE TABLE IF NOT EXISTS audit (
    at TEXT NOT NULL, request_id INTEGER NOT NULL, actor TEXT NOT NULL, event TEXT NOT NULL
);
"""


class RequestStore:
    def __init__(self, path: Path | str) -> None:
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def create(self, submitted_by: str, complaint: str, amount: int, reason: str) -> int:
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO requests (submitted_by, complaint, proposed_amount_inr, reason, status) "
                "VALUES (?, ?, ?, ?, 'pending')", (submitted_by, complaint, amount, reason))
            self._log(cursor.lastrowid, "agent", f"proposed INR {amount}")
        return cursor.lastrowid

    def get(self, request_id: int) -> dict:
        row = self.db.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()
        if row is None:
            raise KeyError(f"No request {request_id}")
        return dict(row)

    def pending(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM requests WHERE status = 'pending'")]

    def move(self, request_id: int, old: str, new: str, actor: str, event: str,
             amount: int | None = None) -> bool:
        """Change status only if it is still `old`. Two people clicking at once cannot both win."""
        with self.db:
            changed = self.db.execute(
                "UPDATE requests SET status = ?, final_amount_inr = COALESCE(?, final_amount_inr), "
                "decided_by = COALESCE(decided_by, ?) WHERE id = ? AND status = ?",
                (new, amount, actor, request_id, old)).rowcount == 1
            if changed:
                self._log(request_id, actor, event)
        return changed

    def audit(self, request_id: int) -> list[str]:
        rows = self.db.execute("SELECT * FROM audit WHERE request_id = ? ORDER BY rowid", (request_id,))
        return [f"{r['at']}  {r['actor']}: {r['event']}" for r in rows]

    def _log(self, request_id: int, actor: str, event: str) -> None:
        now = datetime.now(UTC).isoformat(timespec="seconds")
        self.db.execute("INSERT INTO audit VALUES (?, ?, ?, ?)", (now, request_id, actor, event))
