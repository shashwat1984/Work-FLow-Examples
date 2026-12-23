"""delegate(objective) goes down the tree; Report comes back up.

Each manager sees only its direct reports' summaries, not everyone's details.
That keeps each context small, which is the main reason to use a hierarchy.
"""

from concurrent.futures import ThreadPoolExecutor

from agentkit import LLMClient, LLMError, xml
from hierarchical.models import Delegation, OrgNode, Report, WorkItem

DELEGATE = """You are the {role}. Split your objective among your direct reports.
Give each one that is needed a clear, separate objective. Use only the names listed."""
DO_WORK = """You are the {role}. Deliver your objective: state the deliverable in one sentence, estimate
effort in days, and name a blocker only if someone above you must clear it."""
SUMMARISE = """You are the {role}. Summarise your team's reports for your own manager in at most two
sentences. Mention every blocker. Use the total given; do not calculate."""


class ProgrammeOffice:
    def __init__(self, llm: LLMClient, max_depth: int = 4) -> None:
        self.llm, self.max_depth = llm, max_depth

    def run(self, node: OrgNode, objective: str, depth: int = 1) -> Report:
        if depth > self.max_depth:
            raise LLMError(f"Hierarchy is deeper than {self.max_depth} levels")
        if not node.children:
            item = self.llm.json(task=f"work_{node.name}", tier="fast", schema=WorkItem,
                                 system=DO_WORK.format(role=node.role), user=xml("objective", objective))
            return Report(name=node.name, objective=objective, summary=item.deliverable,
                          effort_days=item.effort_days, blockers=[item.blocker] if item.blocker else [])

        plan = self.llm.json(
            task=f"delegate_{node.name}", tier="deep" if depth == 1 else "balanced", schema=Delegation,
            system=DELEGATE.format(role=node.role),
            user=xml("objective", objective) + "\n"
            + xml("direct_reports", [{"name": c.name, "role": c.role} for c in node.children]))
        jobs = self._check(node, plan)
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            reports = list(pool.map(lambda job: self.run(job[0], job[1], depth + 1), jobs))

        effort = sum(r.effort_days for r in reports)
        blockers = [b for r in reports for b in r.blockers]
        summary = self.llm.text(
            task=f"summarise_{node.name}", tier="balanced", system=SUMMARISE.format(role=node.role),
            user="\n".join([
                xml("reports", [{"name": r.name, "summary": r.summary} for r in reports]),
                xml("total_effort_days", effort), xml("blockers", blockers)]))
        return Report(name=node.name, objective=objective, summary=summary, effort_days=effort,
                      blockers=blockers, children=reports)

    @staticmethod
    def _check(node: OrgNode, plan: Delegation) -> list[tuple[OrgNode, str]]:
        """A manager can delegate only to its own direct reports."""
        team = {c.name: c for c in node.children}
        strangers = [a.child for a in plan.assignments if a.child not in team]
        if strangers:
            raise LLMError(f"{node.name} tried to delegate to unknown agents: {strangers}")
        jobs = {a.child: a.objective for a in plan.assignments}
        if not jobs:
            raise LLMError(f"{node.name} delegated nothing")
        return [(team[name], objective) for name, objective in jobs.items()]
