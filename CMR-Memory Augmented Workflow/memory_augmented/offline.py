"""Simulated assistant that shows whether a remembered fact reached the prompt."""

import re

from agentkit import LLMRequest

PATTERNS = {
    "language preference": r"(?:prefer|speak to me in) (\w+)",
    "travel": r"travel(?:ling)? to ([A-Z]\w+)",
    "plan": r"on the (\w+ \d+) plan",
    "card": r"card number is ([\d ]+)",  # proposed on purpose, to show the store refusing it
}


def extract(request: LLMRequest) -> dict:
    message = request.tag("message")
    found = {topic: re.search(pattern, message) for topic, pattern in PATTERNS.items()}
    return {"facts": [{"topic": t, "fact": m.group(1).strip()} for t, m in found.items() if m]}


def reply(request: LLMRequest) -> str:
    facts, message = request.tag_json("remembered_facts"), request.tag("message").lower()
    if "roaming" in message:
        if "travel" in facts:
            return f"For {facts['travel']}, switch roaming on in the app 24 hours before you fly" + (
                f". Your {facts['plan']} plan supports it." if "plan" in facts else ".")
        return "Which country are you travelling to?"
    if "language" in message:
        return f"We will write to you in {facts.get('language preference', 'English')}."
    return "Thank you, noted."


HANDLERS = {
    "reply": reply, "extract": extract,
    "summarise": lambda r: f"{r.tag('summary')} {len(r.tag_json('older'))} older messages covered.".strip(),
}
