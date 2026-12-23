from pydantic import BaseModel, Field


class Incident(BaseModel):
    reference: str
    service: str
    area: str
    started: str
    expected_fix: str
    workaround: str


class Evaluation(BaseModel):
    clarity: int = Field(description="1 to 5")
    empathy: int = Field(description="1 to 5")
    feedback: list[str] = Field(description="Specific changes that would raise the scores")


class Attempt(BaseModel):
    number: int
    text: str
    score: float
    passed: bool
    feedback: list[str]


class OptimiserResult(BaseModel):
    best: Attempt
    attempts: list[Attempt]
    stop_reason: str
