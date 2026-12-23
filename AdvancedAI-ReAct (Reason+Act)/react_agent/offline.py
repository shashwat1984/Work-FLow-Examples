"""Simulated engineer: each decision depends on the last observation, not on a fixed script."""

import re

from agentkit import LLMRequest


def decide(request: LLMRequest) -> dict:
    trail = request.tag_json("trail")
    site = re.search(r"\bSITE-\d+", request.tag("ticket"))
    if not trail:
        return _turn("Start with the alarms at the affected site.", "check_alarms", site.group())
    last = trail[-1]
    seen = last["observation"]
    link = re.search(r"\bLINK-\d+", seen)
    if last["action"] == "check_alarms" and link:
        return _turn(f"The site is up but {link.group()} is reported down, so check the link.",
                     "check_link", link.group())
    if last["action"] == "check_alarms":
        return _turn("The site itself is not answering, so check its power.", "check_power", site.group())
    if last["action"] == "check_link":
        return _turn("The link failed suddenly. A recent change may explain it.",
                     "recent_changes", last["target"])
    if last["action"] == "recent_changes":
        return _turn("The change time matches the fault time.", "finish",
                     f"{last['target']} was taken down by {seen}")
    return _turn("The power reading explains the outage.", "finish", f"{last['target']}: {seen}")


def _turn(rationale, action, target):
    return {"rationale": rationale, "action": action, "target": target}


HANDLERS = {"decide": decide}
