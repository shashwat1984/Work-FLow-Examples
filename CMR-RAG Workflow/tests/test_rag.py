from pathlib import Path

import pytest
from rag.offline import HANDLERS
from rag.workflow import PolicyAssistant

from agentkit.llm import OfflineClient
from agentkit.retrieval import load_markdown_chunks

CHUNKS = load_markdown_chunks(Path(__file__).parents[1] / "data/policies")


@pytest.mark.parametrize(("question", "source", "fact"), [
    ("Charges for my Travel Platinum card overseas?", "fees#international-transaction-fee", "1.5%"),
    ("How many days to dispute a transaction?", "disputes#raising-a-dispute", "120 days"),
])
def test_answer_and_source(question, source, fact):
    result = PolicyAssistant(OfflineClient(HANDLERS), CHUNKS).ask(question)
    assert result.status == "answered" and result.citations == [source] and fact in result.answer


def test_off_topic_question_costs_nothing():
    llm = OfflineClient(HANDLERS)
    assert PolicyAssistant(llm, CHUNKS).ask("Who won the cricket match yesterday?").status == "not_found"
    assert llm.trace.calls == []


@pytest.mark.parametrize("citations", [[], ["made-up#source"]])
def test_answer_without_a_real_source_is_blocked(citations):
    fake = {"answered": True, "answer": "It is free.", "citations": citations}
    llm = OfflineClient({"answer": lambda r: fake})
    result = PolicyAssistant(llm, CHUNKS).ask("Is a replacement card free?")
    assert result.status == "failed_citation_check" and "free" not in result.answer
