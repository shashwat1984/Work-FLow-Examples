"""Assess the sample merchants and show the time saved by running in parallel."""

import time
from pathlib import Path

from parallelization.offline import HANDLERS
from parallelization.workflow import MerchantOnboarding

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    started = time.perf_counter()
    for application in read_json(Path(__file__).parent / "data/merchants.json"):
        d = MerchantOnboarding(llm, workers=args.workers).run(application)
        heading(f"{d.merchant}: {d.overall}")
        print(f"Why: {d.explanation}")
        for name, review in d.sections.items():
            print(f"  section {name:<11} {review.risk:<7} {'; '.join(review.findings)}")
        print("  votes  ", ", ".join(f"{n}={v.risk}" for n, v in d.votes.items()))
    wall = time.perf_counter() - started
    one_by_one = sum(c.seconds for c in llm.trace.calls)
    print(f"\nTime in model calls added up: {one_by_one:.1f}s | actual time: {wall:.1f}s")


if __name__ == "__main__":
    run_example("Parallelization: merchant onboarding", HANDLERS, body,
                lambda p: p.add_argument("--workers", type=int, default=4))
