from __future__ import annotations

from pydantic import BaseModel, Field


class OrgNode(BaseModel):
    """One box in the organisation chart. Boxes with children are managers."""

    name: str
    role: str
    children: list[OrgNode] = []


class Assignment(BaseModel):
    child: str = Field(description="Name of a direct report")
    objective: str = Field(description="What that report must deliver")


class Delegation(BaseModel):
    assignments: list[Assignment]


class WorkItem(BaseModel):
    """What a specialist returns."""

    deliverable: str
    effort_days: int
    blocker: str | None = Field(description="Something only a manager can clear, or null")


class Report(BaseModel):
    """The same shape at every level, which is what lets the tree be any depth."""

    name: str
    objective: str
    summary: str
    effort_days: int
    blockers: list[str]
    children: list[Report] = []
