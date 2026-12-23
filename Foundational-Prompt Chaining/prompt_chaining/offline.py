"""Simulated model replies, so the chain runs without an API key."""

import re

from agentkit import LLMRequest

EVIDENCE_NEEDED = {
    "not_received": ["Order confirmation", "Messages exchanged with the merchant"],
    "unauthorised": ["Signed fraud declaration"],
    "duplicate": ["Proof of the first payment"],
    "other": ["A description of the problem"],
}


def extract_facts(request: LLMRequest) -> dict:
    text = request.tag("statement")
    amount = re.search(r"(?:Rs\.?|INR)\s*([\d,]+(?:\.\d+)?)", text)
    merchant = re.search(r"\b(?:from|at|by|to) ([A-Z]\w+(?: [A-Z]\w+)*)", text)
    lowered = text.lower()
    if "never arrived" in lowered or "not received" in lowered:
        reason = "not_received"
    elif "did not make" in lowered:
        reason = "unauthorised"
    elif "twice" in lowered:
        reason = "duplicate"
    else:
        reason = "other"
    evidence = [name for name in ("order confirmation", "screenshot", "email") if name in lowered]
    return {
        "claimed_amount_inr": float(amount.group(1).replace(",", "")) if amount else 0,
        "merchant": merchant.group(1) if merchant else "Unknown",
        "reason": reason,
        "evidence": evidence,
    }


def assess(request: LLMRequest) -> dict:
    facts = request.tag_json("facts")
    have = " ".join(facts["evidence"]).lower()
    return {
        "summary": f"The customer disputes INR {facts['claimed_amount_inr']:,.2f} at "
                   f"{facts['merchant']} ({facts['reason'].replace('_', ' ')}).",
        "missing_evidence": [e for e in EVIDENCE_NEEDED[facts["reason"]] if e.lower() not in have],
    }


def draft_letter(request: LLMRequest) -> str:
    facts, assessment = request.tag_json("facts"), request.tag_json("assessment")
    letter = (
        f"Dear {request.tag('customer_name')},\n\n"
        f"We have registered your dispute under case {request.tag('case_id')} for "
        f"INR {facts['claimed_amount_inr']:,.2f} at {facts['merchant']}, on your card ending "
        f"{request.tag('card_last4')}.\n"
    )
    if assessment["missing_evidence"]:
        letter += "Please send us: " + "; ".join(assessment["missing_evidence"]) + ".\n"
    if not request.tag_json("fix_these_problems"):
        # The first draft contains a deliberate mistake so you can watch gate 2 catch it.
        return letter + "Your money will be refunded shortly.\n\nCard Disputes Team"
    return letter + "We will write to you when our review is complete.\n\nCard Disputes Team"


HANDLERS = {"extract_facts": extract_facts, "assess": assess, "draft_letter": draft_letter}
