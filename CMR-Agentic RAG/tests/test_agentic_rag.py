from pathlib import Path

import pytest
from agentic_rag.offline import HANDLERS
from agentic_rag.sources import KnowledgeSources
from agentic_rag.workflow import ResearchAgent

from agentkit.llm import OfflineClient

DATA = Path(__file__).parents[1] / "data"
QUESTION = "Do I get free lounge access?"


def ask(customer="C100", question=QUESTION, max_searches=5, **overrides):
    llm = OfflineClient({**HANDLERS, **overrides})
    return ResearchAgent(llm, KnowledgeSources(DATA, customer), max_searches).ask(question)


@pytest.mark.parametrize(("customer", "start"), [("C100", "Not this quarter"), ("C300", "Yes")])
def test_combines_a_rule_with_customer_facts(customer, start):
    result = ask(customer)
    assert result.answer.startswith(start)
    assert [s.source for s in result.searches] == ["customer_record", "policies", "customer_record"]


def test_later_query_uses_an_earlier_finding():
    assert "Travel Platinum" in ask().searches[1].query


def test_gives_up_instead_of_guessing():
    assert ask(question="Which stocks should I buy?").status == "gave_up"


def test_search_budget_is_enforced():
    again = {"action": "search", "source": "policies", "query": "lounge", "missing": "x"}
    result = ask(max_searches=2, decide=lambda r: again)
    assert result.status == "budget_reached" and len(result.searches) == 2


def test_made_up_citation_is_blocked():
    fake = {"answer": "Yes!", "citations": ["policies#invented"]}
    assert ask(answer=lambda r: fake).status == "failed_citation_check"
