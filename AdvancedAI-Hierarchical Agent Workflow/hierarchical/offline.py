"""Simulated managers and specialists for the sample organisation."""

from agentkit import LLMRequest

WORK = {
    "data_migration": ("Move 4 million accounts in three waves with reconciliation", 45, None),
    "integration": ("Connect the new billing engine to CRM and payments", 30,
                    "The CRM vendor has not confirmed its test slot"),
    "contact_centre": ("Train 200 agents and prepare scripts", 15, None),
    "bill_operations": ("Run old and new bills side by side for one cycle", 25, None),
    "communications": ("Tell customers about the new bill format in four languages", 10, None),
}


def _delegate(request: LLMRequest) -> dict:
    return {"assignments": [{"child": r["name"], "objective": f"{r['role']}: your part of '{request.tag('objective')}'"}
                            for r in request.tag_json("direct_reports")]}


def _summarise(request: LLMRequest) -> str:
    names = ", ".join(r["name"].replace("_", " ") for r in request.tag_json("reports"))
    blockers = request.tag_json("blockers")
    tail = f"Blocked: {blockers[0]}." if blockers else "No blockers."
    return f"Covers {names}; {request.tag('total_effort_days')} days in total. {tail}"


def _work(name):
    deliverable, days, blocker = WORK[name]
    return lambda request: {"deliverable": deliverable, "effort_days": days, "blocker": blocker}


MANAGERS = ("programme_director", "technology_lead", "operations_lead", "change_lead")
HANDLERS = {
    **{f"delegate_{m}": _delegate for m in MANAGERS},
    **{f"summarise_{m}": _summarise for m in MANAGERS},
    **{f"work_{name}": _work(name) for name in WORK},
}
