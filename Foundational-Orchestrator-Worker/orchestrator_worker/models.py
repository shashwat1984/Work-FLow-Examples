from typing import Literal

from pydantic import BaseModel, Field

WorkerType = Literal["security", "integration", "customer_impact", "compliance", "testing"]


class Subtask(BaseModel):
    id: str
    worker: WorkerType
    instruction: str = Field(description="Self-contained: the worker sees only this and the request")


class Plan(BaseModel):
    reasoning: str = Field(description="One sentence on why these subtasks are enough")
    subtasks: list[Subtask]


class WorkerReport(BaseModel):
    findings: list[str]
    effort_days: int
    blocker: bool


class ImpactAssessment(BaseModel):
    title: str
    plan: Plan
    reports: dict[str, WorkerReport]
    failed: list[str]
    total_effort_days: int
    blockers: list[str]
    summary: str
