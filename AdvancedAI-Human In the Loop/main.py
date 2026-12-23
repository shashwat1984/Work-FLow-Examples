"""Demo:      python main.py
Real use:  python main.py submit --by asha --text "No service for 6 days"
           python main.py list
           python main.py approve 1 --by vikram [--amount 1500]
           python main.py reject 1 --by vikram --reason "Already credited"
"""

import tempfile
from pathlib import Path

from human_in_the_loop.offline import HANDLERS
from human_in_the_loop.store import RequestStore
from human_in_the_loop.workflow import ApprovalError, GoodwillDesk

from agentkit.cli import heading, read_json, run_example

HERE = Path(__file__).parent


def show(r):
    final = f", final INR {r['final_amount_inr']}" if r["final_amount_inr"] is not None else ""
    print(f"#{r['id']} {r['status'].upper()}: proposed INR {r['proposed_amount_inr']}{final}. {r['reason']}")


def demo(llm):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "demo.db"
        store = RequestStore(path)
        heading("Agent proposes")
        for complaint in read_json(HERE / "data/complaints.json"):
            show(GoodwillDesk(store, llm).submit("asha", complaint))
        store.close()  # the program could stop here and resume tomorrow

        store = RequestStore(path)
        desk = GoodwillDesk(store)
        heading("Later, a person reviews")
        try:
            desk.approve(2, "asha")
        except ApprovalError as exc:
            print(f"asha tries to approve #2: {exc}")
        show(desk.approve(2, "vikram", amount=2000))
        show(desk.reject(3, "vikram", "Amount needs evidence of the outage"))
        heading("Audit trail for #2")
        print("\n".join(line.split("  ", 1)[1] for line in store.audit(2)))
        store.close()


def body(llm, args):
    if args.command is None:
        return demo(llm)
    store = RequestStore(HERE / "requests.db")
    desk = GoodwillDesk(store, llm)
    try:
        if args.command == "submit":
            show(desk.submit(args.by, args.text))
        elif args.command == "list":
            for request in store.pending():
                show(request)
        elif args.command == "approve":
            show(desk.approve(args.id, args.by, args.amount))
        else:
            show(desk.reject(args.id, args.by, args.reason))
    except (ApprovalError, KeyError) as exc:
        print(f"Not done: {exc}")
        raise SystemExit(1) from exc
    finally:
        store.close()


def arguments(parser):
    commands = parser.add_subparsers(dest="command")
    submit = commands.add_parser("submit")
    submit.add_argument("--text", required=True)
    commands.add_parser("list")
    approve = commands.add_parser("approve")
    approve.add_argument("--amount", type=int)
    reject = commands.add_parser("reject")
    reject.add_argument("--reason", required=True)
    for command in (submit, approve, reject):
        command.add_argument("--by", required=True, help="your name")
    for command in (approve, reject):
        command.add_argument("id", type=int)


if __name__ == "__main__":
    run_example("Human in the Loop: goodwill credit approval", HANDLERS, body, arguments)
