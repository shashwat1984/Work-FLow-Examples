"""Compare every strategy on the labelled questions, then show one question in detail."""

from pathlib import Path

from query_transformation.offline import HANDLERS
from query_transformation.workflow import STRATEGIES, TransformingRetriever, compare

from agentkit.cli import heading, read_json, run_example
from agentkit.retrieval import load_markdown_chunks

DATA = Path(__file__).parent / "data"


def body(llm, args):
    retriever = TransformingRetriever(llm, load_markdown_chunks(DATA / "help"))
    cases = read_json(DATA / "evaluation.json")
    if not args.question:
        heading(f"Recall in the top 2 results, {len(cases)} labelled questions")
        for strategy, score in compare(retriever, cases).items():
            print(f"  {strategy:<12} {score:>4.0%}  {'#' * round(score * 30)}")
        if llm.settings.mode == "offline":
            print("  (Offline rewrites come from a hand-made dictionary, so these scores only show how to")
            print("   measure. Run with --mode live to measure Claude.)")
    question = args.question or cases[2]["question"]
    heading(question)
    for strategy in ("none", *STRATEGIES):
        r = retriever.search(question, strategy)
        print(f"  {strategy:<12} {r.ids}")
        for query in r.queries[1:]:
            print(f"               searched: {query}")


if __name__ == "__main__":
    run_example("Query Transformation: telecom help search", HANDLERS, body,
                lambda p: p.add_argument("--question", help="your own question"))
