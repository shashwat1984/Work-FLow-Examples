"""Simulated answers."""

from agentkit import LLMRequest


def answer(request: LLMRequest) -> str:
    question = request.tag("question").lower()
    for price in ("799", "999"):
        if price in question:
            return f"The Infinity {price} plan costs INR {price} a month."
    if "roaming" in question:
        return "Open the app, choose Services, then Roaming, and switch it on."
    return "Please see the Plans page in the app."


HANDLERS = {"answer": answer}
