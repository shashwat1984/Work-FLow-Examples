"""Simulated reviewers. Each waits briefly so the time saved by running in parallel is visible."""

import time

from agentkit import LLMRequest

SIMULATED_LATENCY = 0.2


def _review(rules):
    def handler(request: LLMRequest) -> dict:
        time.sleep(SIMULATED_LATENCY)
        data = request.tag_json("section")
        findings = [(risk, text.format(**data)) for risk, test, text in rules if test(data)]
        order = ["low", "medium", "high"]
        risk = max((r for r, _ in findings), key=order.index, default="low")
        return {"risk": risk, "findings": [t for _, t in findings] or ["No concerns found"]}
    return handler


def _vote(threshold_high: int, medium_counts: bool):
    def handler(request: LLMRequest) -> dict:
        time.sleep(SIMULATED_LATENCY)
        risks = [r["risk"] for r in request.tag_json("reviews").values()]
        score = 2 * risks.count("high") + risks.count("medium") * medium_counts
        risk = "high" if score >= threshold_high else "medium" if score else "low"
        return {"risk": risk, "reason": f"{risks.count('high')} high and {risks.count('medium')} medium sections"}
    return handler


HANDLERS = {
    "review_identity": _review([
        ("high", lambda d: d["registered_name"] != d["bank_account_name"],
         "Registered name '{registered_name}' differs from bank account name '{bank_account_name}'")]),
    "review_financial": _review([
        ("high", lambda d: d["chargeback_rate_pct"] > 1, "Chargeback rate is {chargeback_rate_pct}%"),
        ("medium", lambda d: d["months_trading"] < 12, "Trading for only {months_trading} months")]),
    "review_website": _review([
        ("medium", lambda d: not d["refund_policy"], "No refund policy is published")]),
    "review_operations": _review([
        ("medium", lambda d: d["delivery_days"] > 21, "Delivery takes {delivery_days} days")]),
    "vote_strict": _vote(2, True),
    "vote_balanced": _vote(4, True),
    "vote_commercial": _vote(4, False),
}
