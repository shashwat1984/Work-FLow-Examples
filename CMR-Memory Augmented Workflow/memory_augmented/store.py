"""Long-term memory: one current value per topic, per customer, that can be deleted."""

import re
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    customer_id TEXT NOT NULL, topic TEXT NOT NULL, fact TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_id, topic)
);
"""
# Things that must never be stored, whatever the model proposes.
SENSITIVE = [
    re.compile(r"\b(?:\d[ -]?){12,19}\b"),                     # card and account numbers
    re.compile(r"\b(?:otp|pin|cvv|password)\b", re.IGNORECASE),
]


class MemoryStore:
    def __init__(self, path: Path | str) -> None:
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def save(self, customer_id: str, topic: str, fact: str) -> bool:
        """Returns False when the fact is refused. A newer fact replaces the older one."""
        if any(p.search(fact) or p.search(topic) for p in SENSITIVE):
            return False
        with self.db:
            self.db.execute(
                "INSERT INTO memories (customer_id, topic, fact) VALUES (?, ?, ?) "
                "ON CONFLICT (customer_id, topic) DO UPDATE SET fact = excluded.fact, "
                "updated_at = CURRENT_TIMESTAMP", (customer_id, topic.strip().lower(), fact))
        return True

    def all(self, customer_id: str) -> dict[str, str]:
        rows = self.db.execute(
            "SELECT topic, fact FROM memories WHERE customer_id = ? ORDER BY topic", (customer_id,))
        return dict(rows.fetchall())

    def forget(self, customer_id: str) -> int:
        with self.db:
            return self.db.execute(
                "DELETE FROM memories WHERE customer_id = ?", (customer_id,)).rowcount
