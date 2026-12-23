from pathlib import Path

import pytest
from query_transformation.offline import HANDLERS
from query_transformation.workflow import TransformingRetriever, compare, recall

from agentkit import LLMError
from agentkit.cli import read_json
from agentkit.llm import OfflineClient
from agentkit.retrieval import load_markdown_chunks

DATA = Path(__file__).parents[1] / "data"


def retriever(handlers=HANDLERS):
    return TransformingRetriever(OfflineClient(handlers), load_markdown_chunks(DATA / "help"))


def test_official_wording_finds_what_slang_misses():
    question = "can I keep my number if I switch to you"
    target = "sim#mobile-number-portability"
    assert target not in retriever().search(question).ids
    assert target in retriever().search(question, "rewrite").ids


def test_decompose_covers_both_halves_of_a_double_question():
    ids = retriever().search("I need a new sim and my net is crawling", "decompose").ids
    assert set(ids) == {"sim#sim-replacement", "network#mobile-data-speed-reduced"}


def test_original_question_is_always_searched():
    result = retriever({"rewrite": lambda r: {"queries": ["nonsense zzz"]}}).search("sim replacement", "rewrite")
    assert result.ids[0] == "sim#sim-replacement"


def test_failed_transformation_falls_back_to_plain_search():
    def broken(_):
        raise LLMError("timeout")
    assert retriever({"rewrite": broken}).search("sim replacement", "rewrite").ids


def test_evaluation():
    scores = compare(retriever(), read_json(DATA / "evaluation.json"))
    assert scores["rewrite"] > scores["none"]
    assert recall(["a"], ["a", "b"]) == pytest.approx(0.5)
