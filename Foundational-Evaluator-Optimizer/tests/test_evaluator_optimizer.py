from pathlib import Path

import pytest
from evaluator_optimizer.models import Incident
from evaluator_optimizer.offline import HANDLERS
from evaluator_optimizer.workflow import OutageNoticeOptimiser, check_rules

from agentkit.cli import read_json
from agentkit.llm import OfflineClient


@pytest.fixture
def incident():
    return Incident.model_validate(read_json(Path(__file__).parents[1] / "data/incident.json"))


def test_text_improves_until_it_passes(incident):
    result = OutageNoticeOptimiser(OfflineClient(HANDLERS)).run(incident)
    scores = [a.score for a in result.attempts]
    assert result.stop_reason == "passed" and scores == sorted(scores)
    assert check_rules(incident, result.best.text) == []


def test_stops_when_there_is_no_progress(incident):
    llm = OfflineClient({**HANDLERS, "generate": lambda r: "Service degradation"})
    result = OutageNoticeOptimiser(llm, max_attempts=10).run(incident)
    assert result.stop_reason == "no improvement in two attempts"
    assert len(result.attempts) == 3 and not result.best.passed


def test_best_attempt_wins_even_if_it_is_not_last(incident):
    texts = iter(["Sorry, INC-7781, fixed by soon", "degradation"])
    llm = OfflineClient({**HANDLERS, "generate": lambda r: next(texts)})
    assert OutageNoticeOptimiser(llm, max_attempts=2).run(incident).best.number == 1


def test_model_score_cannot_override_a_rule(incident):
    perfect = {"clarity": 5, "empathy": 5, "feedback": []}
    llm = OfflineClient({"generate": lambda r: "x" * 400, "evaluate": lambda r: perfect})
    assert not OutageNoticeOptimiser(llm, max_attempts=1).run(incident).best.passed
