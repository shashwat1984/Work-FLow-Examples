"""Simulated proposer: the amount grows with the length of the outage."""

import re

from agentkit import LLMRequest


def propose(request: LLMRequest) -> dict:
    days = re.search(r"(\d+) days?", request.tag("complaint"))
    count = int(days.group(1)) if days else 1
    return {"amount_inr": count * 400, "reason": f"Service was unavailable for {count} day(s)."}


HANDLERS = {"propose": propose}
