from pathlib import Path

from multi_agent.offline import HANDLERS
from multi_agent.workflow import CreditLimitPanel

from agentkit.cli import read_json
from agentkit.llm import OfflineClient

APPS = read_json(Path(__file__).parents[1] / "data/applications.json")


def run(index, **overrides):
    return CreditLimitPanel(OfflineClient({**HANDLERS, **overrides})).run(APPS[index])


def test_agents_converge():
    result = run(0)
    assert result.outcome == "agreed" and result.rounds == 2
    first = [p.position.limit_inr for p in result.board if p.round == 1]
    assert min(first) <= result.limit_inr <= max(first)


def test_compliance_cannot_be_outvoted():
    result = run(1)
    assert result.outcome == "vetoed" and result.limit_inr is None and result.rounds == 1


def test_no_agreement_goes_to_a_person_with_the_full_board():
    result = run(2)
    assert result.outcome == "escalated" and len(result.board) == 9


def test_agreed_limit_is_the_lowest_of_the_accepted_range():
    def fixed(limit):
        return lambda r: {"stance": "approve", "limit_inr": limit, "argument": "ok"}
    result = run(0, agent_risk=fixed(200000), agent_customer=fixed(210000), agent_compliance=fixed(205000))
    assert result.limit_inr == 200000
