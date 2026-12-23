"""Two very different sources behind one interface: documents and customer records."""

from pathlib import Path

from agentkit.cli import read_json
from agentkit.retrieval import BM25Index, load_markdown_chunks


class KnowledgeSources:
    def __init__(self, folder: Path, customer_id: str) -> None:
        self._policies = BM25Index(load_markdown_chunks(folder / "policies"))
        # Only the signed-in customer's record is ever loaded for the agent.
        self._record = read_json(folder / "customers.json")[customer_id]
        self.descriptions = {
            "policies": "Card rules, benefits and fees. query = search words",
            "customer_record": "This customer's facts. query = one of: " + ", ".join(self._record),
        }

    def search(self, source: str, query: str) -> list[dict]:
        if source == "policies":
            return [{"id": h.chunk.id, "text": h.chunk.text} for h in self._policies.search(query, k=2)]
        if source == "customer_record" and query in self._record:
            return [{"id": f"customer_record#{query}", "text": f"{query} = {self._record[query]}"}]
        return []
