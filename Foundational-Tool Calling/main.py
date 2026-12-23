"""Ask the card assistant several questions, including one it must refuse to act on alone."""

from pathlib import Path

from tool_calling.bank import CardSystem
from tool_calling.offline import HANDLERS
from tool_calling.workflow import Session, answer

from agentkit.cli import heading, run_example

DEMO = [
    ("How much do I owe?", frozenset()),
    ("Show my big transactions", frozenset()),
    ("What is the balance on card 9023?", frozenset()),  # belongs to another customer
    ("I lost my card, block it", frozenset()),
    ("I lost my card, block it", frozenset({"block:4417"})),  # the app recorded a confirmation
]


def body(llm, args):
    bank = CardSystem.from_file(Path(__file__).parent / "data/customers.json")
    demo = [(args.message, frozenset())] if args.message else DEMO
    for message, confirmed in demo:
        heading(message + (" [confirmed in app]" if confirmed else ""))
        result = answer(llm, bank, Session("C100", confirmed), message)
        for step in result.steps:
            print(f"  tool {step.name}({step.input}){' ERROR' if step.is_error else ''}")
        print(result.text)


if __name__ == "__main__":
    run_example("Tool Calling: card servicing assistant", HANDLERS, body,
                lambda p: p.add_argument("--message", help="your own question"))
