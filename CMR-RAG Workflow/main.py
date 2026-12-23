"""Ask policy questions, including one the documents cannot answer."""

from pathlib import Path

from rag.offline import HANDLERS
from rag.workflow import PolicyAssistant

from agentkit.cli import heading, run_example
from agentkit.retrieval import load_markdown_chunks

DEMO = [
    "What are the charges for using my Travel Platinum card overseas?",
    "How many days do I have to dispute a transaction?",
    "Is a replacement card free?",
    "Can I open a fixed deposit for my daughter?",
]


def body(llm, args):
    chunks = load_markdown_chunks(Path(__file__).parent / "data/policies")
    print(f"Indexed {len(chunks)} passages")
    assistant = PolicyAssistant(llm, chunks)
    for question in [args.question] if args.question else DEMO:
        heading(question)
        result = assistant.ask(question)
        print(f"[{result.status}] {result.answer}")
        print(f"  cites: {result.citations}\n  retrieved: {result.retrieved}")


if __name__ == "__main__":
    run_example("RAG: card policy assistant", HANDLERS, body,
                lambda p: p.add_argument("--question", help="your own question"))
