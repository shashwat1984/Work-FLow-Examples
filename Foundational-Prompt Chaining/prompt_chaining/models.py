"""Data passed between the steps. Typed hand-offs are what make a chain dependable."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class DisputeCase(BaseModel):
    """What the bank already knows (trusted) plus what the customer wrote (untrusted)."""

    case_id: str
    customer_name: str
    card_last4: str
    ledger_amount_inr: float
    transaction_date: date
    reported_date: date
    statement: str


class DisputeFacts(BaseModel):
    """Step 1 output."""

    claimed_amount_inr: float = Field(description="Amount the customer disputes, in rupees")
    merchant: str
    reason: Literal["not_received", "unauthorised", "duplicate", "other"]
    evidence: list[str] = Field(description="Evidence the customer says they have")


class Assessment(BaseModel):
    """Step 2 output."""

    summary: str
    missing_evidence: list[str]


class ChainResult(BaseModel):
    status: Literal["completed", "stopped"]
    stopped_at: str | None = None
    problems: list[str] = []
    facts: DisputeFacts | None = None
    assessment: Assessment | None = None
    letter: str | None = None
