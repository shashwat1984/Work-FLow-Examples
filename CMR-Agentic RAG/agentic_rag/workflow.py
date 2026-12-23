"""decide -> search the chosen source -> grade the results -> decide again -> answer

Plain RAG searches once. This loop handles questions where the second search
depends on what the first one found. The price is more calls and more time.
"""

from typing import Literal

from pydantic import BaseModel, Field

from agentic_rag.sources import KnowledgeSources
from agentkit import LLMClient, xml

DECIDE = """You plan research for a card customer's question. Look at the evidence kept so far and
the searches already tried. Search for the one most important missing fact, or choose answer when the
evidence is enough. Choose give_up if the sources cannot answer. Never repeat a search.

Sources:
{sources}"""
GRADE = """Keep only results that help answer the question. Return their IDs. An empty list is fine."""
ANSWER = """Answer the customer's question using only the evidence. Cite evidence IDs. Under 80 words."""


class NextStep(BaseModel):
    action: Literal["search", "answer", "give_up"]
    source: Literal["policies", "customer_record", "none"]
    query: str
    missing: str = Field(description="The fact this step is looking for, in a few words")


class Grade(BaseModel):
    relevant_ids: list[str]


class FinalAnswer(BaseModel):
    answer: str
    citations: list[str]


class SearchLog(BaseModel):
    source: str
    query: str
    missing: str
    found: list[str]
    kept: list[str]


class ResearchResult(BaseModel):
    status: Literal["answered", "gave_up", "budget_reached", "failed_citation_check"]
    answer: str
    citations: list[str] = []
    searches: list[SearchLog]


class ResearchAgent:
    def __init__(self, llm: LLMClient, sources: KnowledgeSources, max_searches: int = 5) -> None:
        self.llm, self.sources, self.max_searches = llm, sources, max_searches
        self.system = DECIDE.format(
            sources="\n".join(f"- {k}: {v}" for k, v in sources.descriptions.items()))

    def ask(self, question: str) -> ResearchResult:
        evidence: dict[str, str] = {}
        searches: list[SearchLog] = []
        while True:
            state = "\n".join([xml("question", question), xml("evidence", evidence),
                               xml("searches", [s.model_dump() for s in searches])])
            step = self.llm.json(task="decide", tier="deep", schema=NextStep, system=self.system, user=state)
            if step.action == "answer" and evidence:
                return self._answer(question, evidence, searches)
            if step.action != "search":
                return ResearchResult(status="gave_up", searches=searches,
                                      answer="I could not find enough information to answer this.")
            if len(searches) >= self.max_searches:
                return ResearchResult(status="budget_reached", searches=searches,
                                      answer="I stopped searching before finding a full answer.")
            results = self.sources.search(step.source, step.query)
            kept = self._grade(question, step.missing, results) if results else []
            evidence.update({r["id"]: r["text"] for r in results if r["id"] in kept})
            searches.append(SearchLog(source=step.source, query=step.query, missing=step.missing,
                                      found=[r["id"] for r in results], kept=kept))

    def _grade(self, question: str, missing: str, results: list[dict]) -> list[str]:
        grade = self.llm.json(task="grade", tier="fast", schema=Grade, system=GRADE,
                              user="\n".join([xml("question", question), xml("looking_for", missing),
                                              xml("results", results)]))
        return [r["id"] for r in results if r["id"] in grade.relevant_ids]

    def _answer(self, question, evidence, searches) -> ResearchResult:
        final = self.llm.json(task="answer", tier="balanced", schema=FinalAnswer, system=ANSWER,
                              user=xml("question", question) + "\n" + xml("evidence", evidence))
        if not final.citations or not set(final.citations) <= set(evidence):
            return ResearchResult(status="failed_citation_check", searches=searches,
                                  answer="I could not verify an answer to this question.")
        return ResearchResult(status="answered", answer=final.answer, citations=final.citations,
                              searches=searches)
