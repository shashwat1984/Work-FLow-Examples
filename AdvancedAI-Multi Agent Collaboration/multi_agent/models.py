from typing import Literal

from pydantic import BaseModel, Field


class Position(BaseModel):
    stance: Literal["approve", "reject"]
    limit_inr: int = Field(description="The credit limit this agent supports, in rupees")
    argument: str = Field(description="One or two sentences based on the application data")


class Post(BaseModel):
    round: int
    agent: str
    position: Position


class Recommendation(BaseModel):
    outcome: Literal["agreed", "vetoed", "escalated"]
    limit_inr: int | None
    rounds: int
    board: list[Post]
    note: str
