"""A card servicing assistant with four typed tools.

Security rules shown here:
1. The customer ID comes from the login session, never from the model. The model
   cannot ask for another customer's data because no tool accepts a customer ID.
2. Actions that change something need a confirmation that only the app can set.
"""

from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, Field

from agentkit import LLMClient, xml
from agentkit.tools import ToolError, ToolLoopResult, ToolRegistry, run_tool_loop
from tool_calling.bank import CardSystem

SYSTEM = """You are a card servicing assistant. Use the tools for every fact about the customer;
never guess an amount or a status. If a tool says confirmation is required, tell the customer
exactly what will happen and ask them to confirm in the app. Reply in under 80 words."""

Last4 = Annotated[str, Field(description="Last four digits of the card", pattern=r"^\d{4}$")]


class NoInput(BaseModel):
    pass


class CardInput(BaseModel):
    card_last4: Last4


class TransactionsInput(BaseModel):
    card_last4: Last4
    minimum_amount_inr: float = Field(default=0, ge=0, description="Only return amounts at or above this")


@dataclass(frozen=True)
class Session:
    """Built by the app after login. The model never sees or controls it."""

    customer_id: str
    confirmed_actions: frozenset[str] = frozenset()


def build_tools(bank: CardSystem, session: Session) -> ToolRegistry:
    def find(last4: str) -> dict:
        card = bank.card(session.customer_id, last4)
        if card is None:
            raise ToolError(f"This customer has no card ending {last4}. Call list_cards first.")
        return card

    def list_cards(_: NoInput):
        return [{"card_last4": n, "product": c["product"], "status": c["status"]}
                for n, c in bank.cards(session.customer_id).items()]

    def balance(args: CardInput):
        card = find(args.card_last4)
        return {"outstanding_inr": card["outstanding_inr"], "due_date": card["due_date"]}

    def transactions(args: TransactionsInput):
        rows = find(args.card_last4)["transactions"]
        return [t for t in rows if t["amount_inr"] >= args.minimum_amount_inr]

    def block(args: CardInput):
        card = find(args.card_last4)
        if f"block:{args.card_last4}" not in session.confirmed_actions:
            return {"status": "confirmation_required",
                    "effect": f"Card {args.card_last4} stops working at once and is replaced"}
        card["status"] = "blocked"
        return {"status": "blocked"}

    registry = ToolRegistry()
    registry.add("list_cards", "List the signed-in customer's cards.", NoInput, list_cards)
    registry.add("get_balance", "Get the amount owed and due date for one card.", CardInput, balance)
    registry.add("list_transactions", "List recent transactions on one card.", TransactionsInput, transactions)
    registry.add("block_card", "Permanently block one card. Use only when the customer asks to block it.",
                 CardInput, block)
    return registry


def answer(llm: LLMClient, bank: CardSystem, session: Session, message: str) -> ToolLoopResult:
    return run_tool_loop(llm, task="assistant", tier="balanced", system=SYSTEM,
                         user=xml("customer_message", message), registry=build_tools(bank, session))
