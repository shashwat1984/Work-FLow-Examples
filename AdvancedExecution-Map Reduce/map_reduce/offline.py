"""Simulated classifier and writer."""

from agentkit import LLMRequest

THEMES = {
    "billing_error": ("charged", "fee", "bill"),
    "app_failure": ("app", "login", "crash"),
    "delivery_delay": ("deliver", "arrived", "waiting for my card"),
    "poor_service": ("agent", "call", "branch"),
}
ROOT = {
    "billing_error": "Customers are charged fees that were waived or already paid.",
    "app_failure": "The app fails at login after the latest update.",
    "delivery_delay": "New cards take far longer to arrive than promised.",
    "poor_service": "Customers repeat their problem to several agents.",
    "other": "No common problem.",
}


def map_one(request: LLMRequest) -> dict:
    text = request.tag("complaint").lower()
    theme = next((t for t, words in THEMES.items() if any(w in text for w in words)), "other")
    severity = 3 if "twice" in text or "weeks" in text else 2 if "again" in text else 1
    return {"theme": theme, "severity": severity, "issue": " ".join(text.split()[:10])}


def report(request: LLMRequest) -> str:
    themes = request.tag_json("themes")
    worst = max(themes, key=lambda t: t["average_severity"])
    return (f"The largest theme is {themes[0]['theme'].replace('_', ' ')} with {themes[0]['count']} complaints. "
            f"The most severe is {worst['theme'].replace('_', ' ')}, averaging {worst['average_severity']} of 3. "
            f"Start here: {themes[0]['root_problem']}")


HANDLERS = {"map": map_one, "reduce": lambda r: ROOT[r.tag("theme")], "report": report}
