from pathlib import Path

import pytest
from prompt_chaining.models import DisputeCase
from prompt_chaining.offline import HANDLERS
from prompt_chaining.workflow import DisputeChain, check_letter

from agentkit.cli import read_json
from agentkit.llm import OfflineClient

DATA = Path(__file__).parents[1] / "data"


@pytest.fixture
def case():
    return DisputeCase.model_validate(read_json(DATA / "dispute_valid.json"))


def test_gate_2_forces_one_redraft_then_completes(case):
    llm = OfflineClient(HANDLERS)
    result = DisputeChain(llm).run(case)
    assert result.status == "completed"
    assert llm.trace.tasks == ["extract_facts", "assess", "draft_letter", "draft_letter"]
    assert "refunded" not in result.letter


def test_gate_1_stops_before_any_further_model_calls():
    llm = OfflineClient(HANDLERS)
    bad = DisputeCase.model_validate(read_json(DATA / "dispute_mismatch.json"))
    result = DisputeChain(llm).run(bad)
    assert result.stopped_at == "gate_1_facts"
    assert len(result.problems) == 2
    assert llm.trace.tasks == ["extract_facts"]


def test_a_letter_that_never_passes_is_not_released(case):
    handlers = {**HANDLERS, "draft_letter": lambda r: "We guarantee your money."}
    result = DisputeChain(OfflineClient(handlers)).run(case)
    assert result.status == "stopped" and result.stopped_at == "gate_2_letter"


def test_full_card_number_is_caught(case):
    letter = f"{case.customer_name} {case.case_id} card 4111 1111 1111 1111"
    assert check_letter(case, letter) == ["Looks like a full card number is shown"]
