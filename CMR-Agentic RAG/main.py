"""The same question for two customers gives two different, evidence-based answers."""

from pathlib import Path

from agentic_rag.offline import HANDLERS
from agentic_rag.sources import KnowledgeSources
from agentic_rag.workflow import ResearchAgent

from agentkit.cli import heading, run_example

DATA = Path(__file__).parent / "data"
DEMO = [("C100", "Can I use the airport lounge for free this quarter?"),
        ("C300", "Can I use the airport lounge for free this quarter?"),
        ("C100", "Which stocks should I buy?")]


def body(llm, args):
    for customer_id, question in [(args.customer, args.question)] if args.question else DEMO:
        heading(f"{customer_id}: {question}")
        result = ResearchAgent(llm, KnowledgeSources(DATA, customer_id)).ask(question)
        for number, s in enumerate(result.searches, start=1):
            print(f"  search {number}: {s.source}({s.query!r}) to learn {s.missing} -> kept {s.kept or 'nothing'}")
        print(f"[{result.status}] {result.answer}")


def arguments(parser):
    parser.add_argument("--question")
    parser.add_argument("--customer", default="C100", choices=["C100", "C300"])


if __name__ == "__main__":
    run_example("Agentic RAG: benefit eligibility", HANDLERS, body, arguments)
