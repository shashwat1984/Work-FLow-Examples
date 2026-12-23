from typing import Literal

from pydantic import BaseModel, Field


class Decision(BaseModel):
    """One turn of the loop. Exactly one action per turn keeps the trail easy to audit."""

    rationale: str = Field(description="One sentence: what the evidence shows and why this is next")
    action: Literal["check_alarms", "check_power", "check_link", "recent_changes", "finish"]
    target: str = Field(description="ID to act on, or the root cause when action is finish")


class Step(BaseModel):
    rationale: str
    action: str
    target: str
    observation: str


class Diagnosis(BaseModel):
    ticket: str
    root_cause: str | None
    steps: list[Step]
    stop_reason: Literal["finished", "step limit", "repeated action"]
