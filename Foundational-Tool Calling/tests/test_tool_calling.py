from pathlib import Path

import pytest
from tool_calling.bank import CardSystem
from tool_calling.offline import HANDLERS
from tool_calling.workflow import Session, answer, build_tools

from agentkit.llm import OfflineClient, ToolCall


@pytest.fixture
def bank():
    return CardSystem.from_file(Path(__file__).parents[1] / "data/customers.json")


def test_balance_comes_from_the_tool(bank):
    result = answer(OfflineClient(HANDLERS), bank, Session("C100"), "How much do I owe?")
    assert [s.name for s in result.steps] == ["list_cards", "get_balance"]
    assert "18,250.50" in result.text


def test_block_needs_confirmation_from_the_app(bank):
    answer(OfflineClient(HANDLERS), bank, Session("C100"), "block my card")
    assert bank.card("C100", "4417")["status"] == "active"
    answer(OfflineClient(HANDLERS), bank, Session("C100", frozenset({"block:4417"})), "block my card")
    assert bank.card("C100", "4417")["status"] == "blocked"


def test_another_customers_card_is_out_of_reach(bank):
    result = answer(OfflineClient(HANDLERS), bank, Session("C100"), "balance on card 9023")
    assert result.steps[-1].is_error and "910" not in result.text


def test_no_tool_accepts_a_customer_id(bank):
    for tool in build_tools(bank, Session("C100")).definitions():
        assert "customer_id" not in tool["input_schema"].get("properties", {})


def test_bad_input_is_rejected_before_the_tool_runs(bank):
    step = build_tools(bank, Session("C100")).execute(ToolCall("1", "get_balance", {"card_last4": "44"}))
    assert step.is_error and "Invalid input" in step.output
