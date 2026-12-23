"""Simulated classifier (keyword scores) and simulated specialists."""

from agentkit import LLMRequest

KEYWORDS = {
    "billing": ("bill", "charged", "refund", "payment", "recharge", "plan"),
    "technical": ("network", "signal", "broadband", "slow", "router", "sim", "app"),
    "fraud": ("scam", "otp", "someone else"),
    "general": ("store", "open", "hours", "address", "where"),
}


def classify(request: LLMRequest) -> dict:
    words = request.tag("message").lower()
    scores = {c: sum(k in words for k in keys) for c, keys in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    confidence = round(scores[best] / total, 2) if total else 0.2
    return {"category": best, "confidence": confidence,
            "reason": f"Matched {scores[best]} {best} term(s)" if total else "No clear topic"}


HANDLERS = {
    "classify": classify,
    "answer_billing": lambda r: "I can see why that bill looks wrong. Open Bills > Details to compare "
                                "it with your plan, then raise a dispute there if a charge is not yours.",
    "answer_technical": lambda r: "Please restart the router, then test with a cable. If it is still "
                                  "slow, reply with the light colours and we will check the line.",
    "answer_general": lambda r: "You can find your nearest store and its opening hours in the app "
                                "under Help > Stores.",
}
