"""Small, dependency-free search: BM25, a local embedder and rank fusion.

Anthropic does not offer an embedding model. In production, implement
``Embedder`` with a provider of your choice and keep the rest unchanged.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

STOPWORDS = frozenset(
    "a an and any are as at be by can do does for from get have how i if in is it me my of on or our "
    "should so that the their there this to was we what when which will with you your much many "
    "not but am".split()
)


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(w) for w in words if w not in STOPWORDS]


def _stem(word: str) -> str:
    """Very light stemming: 'charges', 'charged' and 'charge' become one term."""
    for suffix in ("ing", "ed", "es", "s", "e"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            return word[: -len(suffix)]
    return word


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    text: str

    @property
    def searchable(self) -> str:
        return f"{self.title}\n{self.text}"


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


def load_markdown_chunks(folder: Path) -> list[Chunk]:
    """One chunk per '## ' section: headings are natural boundaries in policy documents."""
    chunks = []
    for path in sorted(folder.glob("*.md")):
        for section in re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
            heading, _, body = section.partition("\n")
            slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
            chunks.append(Chunk(f"{path.stem}#{slug}", heading.strip(), body.strip()))
    if not chunks:
        raise FileNotFoundError(f"No '## ' sections found in {folder}")
    return chunks


class BM25Index:
    """Keyword search. Strong on exact terms such as product names and codes."""

    def __init__(self, chunks: Sequence[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks, self.k1, self.b = list(chunks), k1, b
        self.counts = [Counter(tokenize(c.searchable)) for c in self.chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.document_frequency = Counter(term for c in self.counts for term in c)

    def search(self, query: str, k: int = 3) -> list[Hit]:
        n = len(self.chunks)
        hits = []
        for chunk, counts, length in zip(self.chunks, self.counts, self.lengths, strict=True):
            score = 0.0
            for term in set(tokenize(query)):
                tf = counts[term]
                if tf:
                    df = self.document_frequency[term]
                    idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                    norm = self.k1 * (1 - self.b + self.b * length / self.average)
                    score += idf * tf * (self.k1 + 1) / (tf + norm)
            if score > 0:
                hits.append(Hit(chunk, score))
        return sorted(hits, key=lambda h: (-h.score, h.chunk.id))[:k]


class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...


class LocalEmbedder:
    """Hashes words into a fixed vector, after mapping known synonyms to one term.

    It measures word overlap, not true meaning. It is here so the examples run
    without another account; swap in a real embedding model for production.
    """

    def __init__(self, synonyms: dict[str, str] | None = None, dimensions: int = 2048) -> None:
        self.dimensions = dimensions
        self.synonyms = {_stem(k): _stem(v) for k, v in (synonyms or {}).items()}

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for term in {self.synonyms.get(t, t) for t in tokenize(text)}:
            digest = hashlib.blake2b(term.encode(), digest_size=4).digest()
            vector[int.from_bytes(digest) % self.dimensions] += 1.0
        length = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / length for v in vector]


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))  # vectors are already unit length


class VectorIndex:
    def __init__(self, chunks: Sequence[Chunk], embedder: Embedder) -> None:
        self.embedder = embedder
        self.rows = [(c, embedder.embed(c.searchable)) for c in chunks]

    def search(self, query: str, k: int = 3) -> list[Hit]:
        q = self.embedder.embed(query)
        hits = [Hit(chunk, cosine(q, vector)) for chunk, vector in self.rows]
        return sorted((h for h in hits if h.score > 0), key=lambda h: (-h.score, h.chunk.id))[:k]


def reciprocal_rank_fusion(rankings: Iterable[Sequence[Hit]], k: int = 3,
                           constant: int = 60) -> list[Hit]:
    """Merge ranked lists by position, so scores on different scales can be combined."""
    scores: dict[str, float] = {}
    chunks: dict[str, Chunk] = {}
    for ranking in rankings:
        for position, hit in enumerate(ranking, start=1):
            chunks[hit.chunk.id] = hit.chunk
            scores[hit.chunk.id] = scores.get(hit.chunk.id, 0.0) + 1 / (constant + position)
    order = sorted(scores, key=lambda cid: (-scores[cid], cid))
    return [Hit(chunks[cid], scores[cid]) for cid in order[:k]]
