"""Three peers discuss a credit limit request on a shared board.

No agent is in charge. After each round, code checks for agreement. Without
agreement by the last round, the case goes to a person with the whole discussion.
The result is a recommendation to a credit officer, not an automated decision.
"""

from concurrent.futures import ThreadPoolExecutor

from agentkit import LLMClient, xml
from multi_agent.models import Position, Post, Recommendation

AGENTS = {
    "risk": "You are the credit risk analyst. Protect the bank from default losses.",
    "customer": "You are the customer value manager. Argue for what serves a good customer.",
    "compliance": "You are the compliance officer. Check income proof and policy limits. "
                  "Reject only for a rule breach.",
}
RULES = """ You are one of three equal colleagues. Read the board, respond to the others' points, and
move toward agreement when their evidence is good. Do not agree only to be polite.
Never use age, gender, religion, or location in your argument."""


class CreditLimitPanel:
    def __init__(self, llm: LLMClient, max_rounds: int = 3, tolerance: float = 0.10) -> None:
        self.llm, self.max_rounds, self.tolerance = llm, max_rounds, tolerance

    def run(self, application: dict) -> Recommendation:
        board: list[Post] = []
        for round_number in range(1, self.max_rounds + 1):
            # All agents see the same board, so nobody gets the advantage of speaking last.
            snapshot = xml("application", application) + "\n" + xml(
                "board", [p.model_dump() for p in board])
            with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
                positions = list(pool.map(lambda name, s=snapshot: self._speak(name, s), AGENTS))
            latest = dict(zip(AGENTS, positions, strict=True))
            board += [Post(round=round_number, agent=a, position=p) for a, p in latest.items()]

            if latest["compliance"].stance == "reject":
                # A rule breach is not something to be outvoted.
                return Recommendation(outcome="vetoed", limit_inr=None, rounds=round_number, board=board,
                                      note=latest["compliance"].argument)
            limits = [p.limit_inr for p in positions]
            agreed = all(p.stance == "approve" for p in positions)
            if agreed and max(limits) - min(limits) <= self.tolerance * max(limits):
                return Recommendation(outcome="agreed", limit_inr=min(limits), rounds=round_number,
                                      board=board, note="All three agents support this limit")
        return Recommendation(outcome="escalated", limit_inr=None, rounds=self.max_rounds, board=board,
                              note="No agreement: a credit officer should decide")

    def _speak(self, name: str, snapshot: str) -> Position:
        return self.llm.json(task=f"agent_{name}", tier="balanced", schema=Position,
                             system=AGENTS[name] + RULES, user=snapshot)
