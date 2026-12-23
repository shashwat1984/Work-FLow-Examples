"""Simulated tool choice: list the cards, pick a tool, then explain the result."""

import json
import re

from agentkit import LLMRequest
from agentkit.llm import use_tools


def assistant(request: LLMRequest):
    message = request.tag("customer_message").lower()
    results = request.tool_results()
    if not results:
        return use_tools(("list_cards", {}))
    name, args, output = results[-1]
    if name == "list_cards":
        asked = re.search(r"\b(\d{4})\b", message)
        card = {"card_last4": asked.group(1) if asked else json.loads(output)[0]["card_last4"]}
        if "block" in message or "lost" in message:
            return use_tools(("block_card", card))
        if "transaction" in message or "spent" in message:
            return use_tools(("list_transactions", {**card, "minimum_amount_inr": 1000}))
        return use_tools(("get_balance", card))
    if output.startswith("This customer has no card"):
        return f"I cannot find a card ending {args['card_last4']} on your profile. Please check the number."
    data = json.loads(output)
    if name == "get_balance":
        return f"You owe INR {data['outstanding_inr']:,.2f} on card {args['card_last4']}, due {data['due_date']}."
    if name == "list_transactions":
        rows = "; ".join(f"{t['date']} {t['merchant']} INR {t['amount_inr']:,.0f}" for t in data)
        return f"Transactions of INR 1,000 or more: {rows}."
    if data["status"] == "confirmation_required":
        return f"{data['effect']}. Please confirm in the app if you want me to go ahead."
    return f"Card {args['card_last4']} is now blocked."


HANDLERS = {"assistant": assistant}
