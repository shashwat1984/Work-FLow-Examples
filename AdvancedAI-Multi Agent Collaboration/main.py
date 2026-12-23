"""Three applications: one agreed, one vetoed, one escalated."""

from pathlib import Path

from multi_agent.offline import HANDLERS
from multi_agent.workflow import CreditLimitPanel

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    for application in read_json(Path(__file__).parent / "data/applications.json"):
        result = CreditLimitPanel(llm).run(application)
        limit = f" at INR {result.limit_inr:,}" if result.limit_inr else ""
        heading(f"{application['id']}: {result.outcome}{limit} after {result.rounds} round(s)")
        for post in result.board:
            p = post.position
            print(f"  R{post.round} {post.agent:<11}{p.stance:<8} INR {p.limit_inr:>7,}  {p.argument}")
        print(f"Note: {result.note}")


if __name__ == "__main__":
    run_example("Multi-Agent Collaboration: credit limit panel", HANDLERS, body)
