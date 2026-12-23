"""A small graph engine: nodes, conditional edges, checkpoints, pause and resume.

Libraries such as LangGraph give you this and more. Reading 90 lines first makes
it much easier to understand what such a library does for you.
"""

import json
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

State = dict[str, Any]
END = "END"


class GraphError(Exception):
    pass


class Pause(Exception):
    """Raised by a node that must wait for something from outside."""


class Checkpoints:
    def __init__(self, path: Path | str) -> None:
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS runs "
                        "(run_id TEXT PRIMARY KEY, next_node TEXT NOT NULL, state TEXT NOT NULL)")

    def save(self, run_id: str, next_node: str, state: State) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO runs VALUES (?, ?, ?)",
                            (run_id, next_node, json.dumps(state)))

    def load(self, run_id: str) -> tuple[str, State] | None:
        row = self.db.execute("SELECT next_node, state FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def close(self) -> None:
        self.db.close()


class Graph:
    def __init__(self, start: str) -> None:
        self.start = start
        self.nodes: dict[str, Callable[[State], State]] = {}
        self.edges: dict[str, tuple[Callable[[State], str], tuple[str, ...]]] = {}

    def add(self, name: str, run: Callable[[State], State], to: str | tuple[str, ...],
            choose: Callable[[State], str] | None = None) -> None:
        """Every possible target is declared, so an undeclared move is caught at once."""
        targets = (to,) if isinstance(to, str) else to
        if len(targets) > 1 and choose is None:
            raise GraphError(f"Node {name} has several targets and needs a choose function")
        self.nodes[name] = run
        self.edges[name] = (choose or (lambda state: targets[0]), targets)

    def validate(self) -> None:
        known = {*self.nodes, END}
        missing = {t for _, targets in self.edges.values() for t in targets} | {self.start}
        if missing - known:
            raise GraphError(f"Unknown nodes: {sorted(missing - known)}")

    def run(self, run_id: str, store: Checkpoints, state: State | None = None,
            max_steps: int = 25) -> tuple[str, State]:
        """Start a run, or continue it from its last checkpoint. Returns (status, state)."""
        self.validate()
        saved = store.load(run_id)
        node, current = saved if saved else (self.start, {"path": []})
        current.update(state or {})
        store.save(run_id, node, current)  # new input must survive a crash too
        for _ in range(max_steps):
            if node == END:
                return "completed", current
            try:
                changes = self.nodes[node](current)
            except Pause as pause:
                return f"waiting: {pause}", current
            current = {**current, **changes, "path": [*current["path"], node]}
            choose, targets = self.edges[node]
            following = choose(current)
            if following not in targets:
                raise GraphError(f"{node} may not move to {following}")
            node = following
            store.save(run_id, node, current)  # saved after each node: a crash repeats one node at most
        raise GraphError(f"More than {max_steps} steps: probably an endless loop")

    def to_mermaid(self) -> str:
        """The diagram is made from the code, so it cannot go out of date."""
        lines = ["stateDiagram-v2", f"    [*] --> {self.start}"]
        for name, (_, targets) in self.edges.items():
            lines += [f"    {name} --> {'[*]' if t == END else t}" for t in targets]
        return "\n".join(lines)
