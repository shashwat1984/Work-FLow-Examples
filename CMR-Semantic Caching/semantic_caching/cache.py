"""The cache itself. A wrong hit is worse than a miss, so every check errs toward a miss."""

import re
import time
from collections.abc import Callable
from dataclasses import dataclass

from agentkit.retrieval import Embedder, cosine


@dataclass(frozen=True)
class Scope:
    """Answers are shared only inside one scope. Changing any field empties the cache for it."""

    language: str
    knowledge_version: str  # change it when plans or policies change
    prompt_version: str


@dataclass
class Entry:
    question: str
    vector: list[float]
    details: frozenset[str]
    answer: str
    expires_at: float


@dataclass(frozen=True)
class Lookup:
    answer: str | None
    similarity: float
    matched: str | None
    note: str


def key_details(question: str, names: frozenset[str]) -> frozenset[str]:
    """Numbers and plan names. '799 plan' and '999 plan' look alike but need different answers."""
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    return frozenset(w for w in words if w.isdigit() or w in names)


class SemanticCache:
    def __init__(self, embedder: Embedder, threshold: float = 0.8, ttl_seconds: float = 3600,
                 names: frozenset[str] = frozenset(), max_entries: int = 1000,
                 clock: Callable[[], float] = time.time) -> None:
        self.embedder, self.threshold, self.ttl = embedder, threshold, ttl_seconds
        self.names, self.max_entries, self.clock = names, max_entries, clock
        self._entries: dict[Scope, list[Entry]] = {}

    def get(self, scope: Scope, question: str) -> Lookup:
        now = self.clock()
        live = [e for e in self._entries.get(scope, []) if e.expires_at > now]
        self._entries[scope] = live
        if not live:
            return Lookup(None, 0.0, None, "cache is empty")
        vector = self.embedder.embed(question)
        best = max(live, key=lambda e: cosine(vector, e.vector))
        similarity = cosine(vector, best.vector)
        if similarity < self.threshold:
            return Lookup(None, similarity, best.question, "below threshold")
        if best.details != key_details(question, self.names):
            return Lookup(None, similarity, best.question, "similar, but a number or name differs")
        return Lookup(best.answer, similarity, best.question, "hit")

    def put(self, scope: Scope, question: str, answer: str) -> None:
        entries = self._entries.setdefault(scope, [])
        entries.append(Entry(question, self.embedder.embed(question), key_details(question, self.names),
                             answer, self.clock() + self.ttl))
        del entries[: -self.max_entries]  # drop the oldest first
