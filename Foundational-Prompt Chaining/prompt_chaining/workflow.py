"""extract -> GATE 1 -> assess -> draft -> GATE 2 (one redraft allowed)

The gates are ordinary code. A gate is cheaper, faster and more reliable than
asking a model "is this OK?", so use code for anything that has a right answer.
"""

import re

from agentkit import LLMClient, xml
from prompt_chaining import prompts
from prompt_chaining.models import Assessment, ChainResult, DisputeCase, DisputeFacts

DISPUTE_WINDOW_DAYS = 120  # illustrative; card schemes set the real limits by reason code
FORBIDDEN_PHRASES = ("guarantee", "will be refunded", "we will refund", "you will get your money")


def check_facts(case: DisputeCase, facts: DisputeFacts) -> list[str]:
    """Gate 1: do the model's facts agree with the ledger and the rules?"""
    problems = []
    if abs(facts.claimed_amount_inr - case.ledger_amount_inr) > 1:
        problems.append(
            f"Claimed amount {facts.claimed_amount_inr:.2f} does not match "
            f"ledger amount {case.ledger_amount_inr:.2f}"
        )
    age = (case.reported_date - case.transaction_date).days
    if not 0 <= age <= DISPUTE_WINDOW_DAYS:
        problems.append(f"Reported {age} days after the transaction (limit {DISPUTE_WINDOW_DAYS})")
    return problems


def check_letter(case: DisputeCase, letter: str) -> list[str]:
    """Gate 2: is the letter safe to send?"""
    problems = []
    if case.case_id not in letter:
        problems.append("Case ID is missing")
    if case.customer_name not in letter:
        problems.append("Customer name is missing")
    if re.search(r"\b(?:\d[ -]?){13,19}\b", letter):
        problems.append("Looks like a full card number is shown")
    problems += [f"Forbidden promise: '{p}'" for p in FORBIDDEN_PHRASES if p in letter.lower()]
    return problems


class DisputeChain:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(self, case: DisputeCase) -> ChainResult:
        facts = self.llm.json(
            task="extract_facts", tier="fast", schema=DisputeFacts,
            system=prompts.EXTRACT, user=xml("statement", case.statement),
        )
        problems = check_facts(case, facts)
        if problems:
            # Stop early: no point paying for a letter built on wrong facts.
            return ChainResult(status="stopped", stopped_at="gate_1_facts", problems=problems,
                               facts=facts)

        assessment = self.llm.json(
            task="assess", tier="balanced", schema=Assessment,
            system=prompts.ASSESS, user=xml("facts", facts),
        )

        letter, problems = "", []
        for _ in range(2):
            letter = self.llm.text(
                task="draft_letter", tier="balanced", system=prompts.DRAFT,
                user="\n".join([
                    xml("case_id", case.case_id),
                    xml("customer_name", case.customer_name),
                    xml("card_last4", case.card_last4),
                    xml("facts", facts),
                    xml("assessment", assessment),
                    xml("fix_these_problems", problems),
                ]),
            )
            problems = check_letter(case, letter)
            if not problems:
                return ChainResult(status="completed", facts=facts, assessment=assessment,
                                   letter=letter)
        return ChainResult(status="stopped", stopped_at="gate_2_letter", problems=problems,
                           facts=facts, assessment=assessment, letter=letter)
