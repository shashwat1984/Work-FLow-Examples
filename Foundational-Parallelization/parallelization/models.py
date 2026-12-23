from typing import Literal

from pydantic import BaseModel, Field

Risk = Literal["low", "medium", "high"]


class SectionReview(BaseModel):
    risk: Risk
    findings: list[str] = Field(description="Short factual findings, each based on the data given")


class Vote(BaseModel):
    risk: Risk
    reason: str


class OnboardingDecision(BaseModel):
    merchant: str
    sections: dict[str, SectionReview]
    failed_sections: list[str]
    votes: dict[str, Vote]
    overall: Literal["approve", "manual_review", "decline_recommended"]
    explanation: str
