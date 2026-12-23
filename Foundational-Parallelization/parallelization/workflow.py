"""Two forms of parallelization in one case study:

SECTIONING  four reviewers each read a different part of the application;
VOTING      three assessors judge the same evidence, and code counts the votes.
"""

from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

from agentkit import LLMClient, LLMError, xml
from parallelization.models import OnboardingDecision, SectionReview, Vote

SECTIONS = {
    "identity": "Check legal identity: registration, owners, and matching names.",
    "financial": "Check financial health: turnover, chargeback rate and refund rate.",
    "website": "Check the website: contact details, refund policy and what is sold.",
    "operations": "Check delivery times, stock model and customer support.",
}
# Different viewpoints give votes that are more independent than asking one prompt three times.
VOTERS = {
    "strict": "You are a cautious acquirer risk officer. Doubt counts against the merchant.",
    "balanced": "You weigh the evidence evenly.",
    "commercial": "You look for reasons to onboard safely, but never ignore a serious finding.",
}
REVIEW = "You review one part of a merchant onboarding file for a card acquirer. Judge only that part. "
VOTE = " Give one overall risk rating for this merchant from the section reviews."

T = TypeVar("T")


def run_parallel(jobs: dict[str, Callable[[], T]], workers: int) -> tuple[dict[str, T], list[str]]:
    """Run every job; one failure must not throw away the others."""
    done, failed = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:  # the pool size caps API concurrency
        futures = {name: pool.submit(job) for name, job in jobs.items()}
        for name, future in futures.items():
            try:
                done[name] = future.result()
            except LLMError:
                failed.append(name)
    return done, failed


class MerchantOnboarding:
    def __init__(self, llm: LLMClient, workers: int = 4) -> None:
        self.llm = llm
        self.workers = workers

    def run(self, application: dict) -> OnboardingDecision:
        def review(name: str) -> SectionReview:
            return self.llm.json(task=f"review_{name}", tier="fast", schema=SectionReview,
                                 system=REVIEW + SECTIONS[name],
                                 user=xml("section", application[name]))

        sections, failed = run_parallel({n: lambda n=n: review(n) for n in SECTIONS}, self.workers)

        evidence = xml("reviews", {n: r.model_dump() for n, r in sections.items()})

        def vote(name: str) -> Vote:
            return self.llm.json(task=f"vote_{name}", tier="balanced", schema=Vote,
                                 system=VOTERS[name] + VOTE, user=evidence)

        votes, failed_votes = run_parallel({n: lambda n=n: vote(n) for n in VOTERS}, self.workers)
        overall, why = self.decide(votes, failed + failed_votes)
        return OnboardingDecision(merchant=application["merchant"], sections=sections,
                                  failed_sections=failed, votes=votes, overall=overall,
                                  explanation=why)

    @staticmethod
    def decide(votes: dict[str, Vote], failed: list[str]) -> tuple[str, str]:
        """The joining rule is code, so it is the same every time and can be audited."""
        if failed:
            return "manual_review", f"Incomplete: no result from {', '.join(failed)}"
        tally = Counter(v.risk for v in votes.values())
        if tally["high"] >= 2:
            return "decline_recommended", f"{tally['high']} of {len(votes)} votes were high risk"
        if tally["high"] == 0 and tally["low"] >= 2:
            return "approve", f"{tally['low']} of {len(votes)} votes were low risk, none high"
        return "manual_review", f"No clear majority: {dict(tally)}"
