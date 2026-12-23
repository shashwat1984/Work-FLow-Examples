"""A read-only SQLite sandbox. Generated SQL is untrusted code and is treated that way."""

import sqlite3
from pathlib import Path

ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
MAX_ROWS = 50
MAX_STEPS = 200_000


class QueryError(Exception):
    pass


class PaymentsDatabase:
    def __init__(self, schema_file: Path) -> None:
        self.schema_sql = schema_file.read_text(encoding="utf-8")
        self._db = sqlite3.connect(":memory:")
        self._db.executescript(self.schema_sql)
        self.schema = "\n".join(
            row[0] for row in self._db.execute("SELECT sql FROM sqlite_master WHERE type = 'table'"))
        # From here on SQLite itself refuses anything except reading.
        self._db.set_authorizer(
            lambda action, *_: sqlite3.SQLITE_OK if action in ALLOWED else sqlite3.SQLITE_DENY)
        self._ticks = 0
        self._db.set_progress_handler(self._limit, 1000)

    def _limit(self) -> bool:
        self._ticks += 1000
        return self._ticks > MAX_STEPS  # True aborts a runaway query

    def query(self, sql: str) -> list[dict]:
        self._ticks = 0
        try:
            cursor = self._db.execute(sql)
            columns = [c[0] for c in cursor.description or []]
            return [dict(zip(columns, row, strict=True)) for row in cursor.fetchmany(MAX_ROWS)]
        except (sqlite3.Error, sqlite3.Warning) as exc:
            raise QueryError(str(exc)) from exc
