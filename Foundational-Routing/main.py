"""Route the sample messages, or one message of your own."""

from pathlib import Path

from routing.offline import HANDLERS
from routing.workflow import Router

from agentkit.cli import read_json, run_example


def body(llm, args):
    messages = [args.message] if args.message else read_json(Path(__file__).parent / "data/messages.json")
    router = Router(llm)
    print(f"\n{'ROUTE':<10} {'DECIDED BY':<11} {'CONF':>4}  {'TIER':<9} MESSAGE")
    for message in messages:
        r = router.handle(message)
        print(f"{r.route:<10} {r.decided_by:<11} {r.confidence:>4.2f}  {r.tier or '-':<9} {message}")
        if args.message:
            print(f"\n{r.reply}")


if __name__ == "__main__":
    run_example("Routing: customer message triage", HANDLERS, body,
                lambda p: p.add_argument("--message", help="your own message"))
