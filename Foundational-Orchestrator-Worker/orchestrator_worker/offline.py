"""Simulated orchestrator and workers."""

from agentkit import LLMRequest

TRIGGERS = {
    "security": ("token", "card number", "encrypt"),
    "integration": ("api", "gateway", "vendor", "token"),
    "customer_impact": ("customer", "sms", "checkout"),
    "compliance": ("card number", "consent", "regulat"),
}
REPORTS = {
    "security": (["Token vault keys need a rotation plan", "Card numbers must leave the logs"], 8, False),
    "integration": (["The gateway API version must be upgraded first"], 12, True),
    "customer_impact": (["Customers will see new wording"], 2, False),
    "compliance": (["Update the PCI DSS scope document"], 4, False),
    "testing": (["Run regression on checkout and refunds"], 6, False),
}


def plan(request: LLMRequest) -> dict:
    change = request.tag_json("change_request")
    text = " ".join(map(str, change.values())).lower()
    workers = [w for w, words in TRIGGERS.items() if any(word in text for word in words)]
    if len(workers) > 2:
        workers.append("testing")
    return {"reasoning": f"The request touches {len(workers)} area(s).",
            "subtasks": [{"id": w, "worker": w, "instruction": f"Assess {w} for: {change['title']}"}
                         for w in workers]}


def _worker(name):
    findings, days, blocker = REPORTS[name]
    return lambda request: {"findings": findings, "effort_days": days, "blocker": blocker}


def synthesise(request: LLMRequest) -> str:
    blockers = request.tag_json("blockers")
    days = request.tag("total_effort_days")
    if blockers:
        return f"Do not start yet. Clear this first: {blockers[0]}. Estimated effort is {days} days."
    return f"Recommended to proceed. Estimated effort is {days} days, with no blockers."


HANDLERS = {"plan": plan, "synthesise": synthesise,
            **{f"worker_{name}": _worker(name) for name in REPORTS}}
