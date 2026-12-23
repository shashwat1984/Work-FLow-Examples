from pathlib import Path

import pytest
from react_agent.network import NetworkTools
from react_agent.offline import HANDLERS
from react_agent.workflow import FaultDiagnoser

from agentkit.cli import read_json
from agentkit.llm import OfflineClient


@pytest.fixture
def data():
    return read_json(Path(__file__).parents[1] / "data/network.json")


def test_path_depends_on_what_is_observed(data):
    agent = FaultDiagnoser(OfflineClient(HANDLERS), NetworkTools(data))
    link, power = (agent.run(t) for t in data["tickets"])
    assert [s.action for s in link.steps] == ["check_alarms", "check_link", "recent_changes"]
    assert [s.action for s in power.steps] == ["check_alarms", "check_power"]
    assert "CHG-5521" in link.root_cause and "battery empty" in power.root_cause


def test_repeated_action_stops_the_loop(data):
    same = {"rationale": "r", "action": "check_power", "target": "SITE-204"}
    agent = FaultDiagnoser(OfflineClient({"decide": lambda r: same}), NetworkTools(data))
    result = agent.run("t")
    assert result.stop_reason == "repeated action" and len(result.steps) == 1


def test_no_conclusion_without_evidence(data):
    guess = {"rationale": "r", "action": "finish", "target": "Probably the weather"}
    agent = FaultDiagnoser(OfflineClient({"decide": lambda r: guess}), NetworkTools(data), max_steps=1)
    assert agent.run("t").root_cause is None


def test_unknown_target_is_an_observation_not_a_crash(data):
    assert NetworkTools(data).run("check_link", "LINK-0").startswith("ERROR")
