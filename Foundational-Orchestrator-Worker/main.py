"""Assess a large and a small change, and see how the plan adapts."""

from pathlib import Path

from orchestrator_worker.offline import HANDLERS
from orchestrator_worker.workflow import ChangeImpactOrchestrator

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    for change in read_json(Path(__file__).parent / "data/changes.json"):
        result = ChangeImpactOrchestrator(llm).run(change)
        heading(result.title)
        print(f"Plan: {len(result.plan.subtasks)} worker(s). {result.plan.reasoning}")
        for name, report in result.reports.items():
            mark = "  BLOCKER" if report.blocker else ""
            print(f"  {name:<20} {report.effort_days:>2} days  {'; '.join(report.findings)}{mark}")
        print(f"Summary: {result.summary}")


if __name__ == "__main__":
    run_example("Orchestrator-Worker: change impact assessment", HANDLERS, body)
