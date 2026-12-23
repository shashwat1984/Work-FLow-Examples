from pathlib import Path

import pytest
from hierarchical.models import OrgNode
from hierarchical.offline import HANDLERS
from hierarchical.workflow import ProgrammeOffice

from agentkit import LLMError
from agentkit.cli import read_json
from agentkit.llm import OfflineClient

DATA = read_json(Path(__file__).parents[1] / "data/programme.json")


@pytest.fixture
def org():
    return OrgNode.model_validate(DATA["organisation"])


def test_effort_and_blockers_roll_up_to_the_top(org):
    report = ProgrammeOffice(OfflineClient(HANDLERS)).run(org, DATA["objective"])
    assert report.effort_days == 125 == sum(c.effort_days for c in report.children)
    assert report.blockers == ["The CRM vendor has not confirmed its test slot"]


def test_the_director_never_sees_specialist_detail(org):
    seen = {}

    def spy(request):
        seen["reports"] = request.tag("reports")
        return "ok"
    ProgrammeOffice(OfflineClient({**HANDLERS, "summarise_programme_director": spy})).run(org, "o")
    assert "technology_lead" in seen["reports"]
    assert "4 million accounts" not in seen["reports"]


def test_a_manager_cannot_reach_past_its_own_team(org):
    skip = {"assignments": [{"child": "integration", "objective": "x"}]}
    llm = OfflineClient({**HANDLERS, "delegate_programme_director": lambda r: skip})
    with pytest.raises(LLMError, match="unknown agents"):
        ProgrammeOffice(llm).run(org, "o")


def test_depth_is_limited(org):
    with pytest.raises(LLMError, match="deeper"):
        ProgrammeOffice(OfflineClient(HANDLERS), max_depth=2).run(org, "o")
