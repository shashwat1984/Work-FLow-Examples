from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["billing", "technical", "fraud", "general"]


class RouteDecision(BaseModel):
    category: Category
    confidence: float = Field(description="0 to 1: how clearly the message fits this category")
    reason: str = Field(description="One short sentence")


class RoutedReply(BaseModel):
    message: str
    route: str
    decided_by: Literal["rule", "model", "fallback"]
    confidence: float
    tier: str | None  # which model tier answered; None when a person takes over
    reply: str
