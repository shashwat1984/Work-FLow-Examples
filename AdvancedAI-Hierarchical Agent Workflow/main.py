"""Plan a billing migration with a three-level team of agents."""

from pathlib import Path

from hierarchical.models import OrgNode
from hierarchical.offline import HANDLERS
from hierarchical.workflow import ProgrammeOffice

from agentkit.cli import read_json, run_example


def show(report, indent=0):
    pad = "    " * indent
    print(f"{pad}{report.name} [{report.effort_days} days]")
    print(f"{pad}  {report.summary}")
    for child in report.children:
        show(child, indent + 1)


def body(llm, args):
    data = read_json(Path(__file__).parent / "data/programme.json")
    print(f"Objective: {data['objective']}\n")
    report = ProgrammeOffice(llm).run(OrgNode.model_validate(data["organisation"]), data["objective"])
    show(report)
    print("\nFor the steering committee:", *(f"\n  BLOCKER: {b}" for b in report.blockers))


if __name__ == "__main__":
    run_example("Hierarchical Agents: billing migration programme", HANDLERS, body)
