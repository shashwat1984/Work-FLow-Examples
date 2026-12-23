from pathlib import Path

import pytest
from orchestrator_worker.offline import HANDLERS
from orchestrator_worker.workflow import ChangeImpactOrchestrator

from agentkit import LLMError
from agentkit.cli import read_json
from agentkit.llm import OfflineClient

BIG, SMALL = read_json(Path(__file__).parents[1] / "data/changes.json")


def test_plan_size_follows_the_request():
    big = ChangeImpactOrchestrator(OfflineClient(HANDLERS)).run(BIG)
    small = ChangeImpactOrchestrator(OfflineClient(HANDLERS)).run(SMALL)
    assert len(big.plan.subtasks) == 5 and big.total_effort_days == 32 and big.blockers
    assert len(small.plan.subtasks) == 1 and not small.blockers


def test_repeated_and_excess_subtasks_are_removed():
    task = {"id": "x", "worker": "testing", "instruction": "Test it"}
    handlers = {**HANDLERS, "plan": lambda r: {"reasoning": "", "subtasks": [task] * 50}}
    result = ChangeImpactOrchestrator(OfflineClient(handlers)).run(SMALL)
    assert list(result.reports) == ["1-testing"]


def test_empty_plan_is_an_error():
    handlers = {**HANDLERS, "plan": lambda r: {"reasoning": "", "subtasks": []}}
    with pytest.raises(LLMError, match="empty plan"):
        ChangeImpactOrchestrator(OfflineClient(handlers)).run(SMALL)


def test_failed_worker_is_reported():
    def broken(_):
        raise LLMError("timeout")
    result = ChangeImpactOrchestrator(OfflineClient({**HANDLERS, "worker_testing": broken})).run(BIG)
    assert result.failed == ["5-testing"]
