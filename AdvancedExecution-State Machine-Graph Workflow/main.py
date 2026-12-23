"""Follow one dispute through pauses, a loop and a simulated restart."""

import tempfile
from pathlib import Path

from state_graph.engine import Checkpoints
from state_graph.offline import HANDLERS
from state_graph.workflow import build_dispute_graph

from agentkit.cli import heading, run_example

STATEMENT = "I paid HomeKart Online Rs 7,499 for a mixer that never arrived."


def body(llm, args):
    graph = build_dispute_graph(llm)
    if args.diagram:
        print(graph.to_mermaid())
        return
    events = [
        ("Customer opens the dispute", {"statement": STATEMENT}),
        ("Two days later: a screenshot arrives", {"evidence": "Screenshot of the order page"}),
        ("A week later: better evidence arrives", {"evidence": "Email where the merchant admits non-delivery"}),
    ]
    with tempfile.TemporaryDirectory() as folder:
        for title, update in events:
            store = Checkpoints(Path(folder) / "runs.db")  # reopened each time, like a new process
            status, state = graph.run("DSP-10421", store, update)
            store.close()
            heading(title)
            print(f"Status: {status}")
            print(f"Path so far: {' -> '.join(state['path'])}")
            if state.get("note"):
                print(f"Assessment: {state['support']}. {state['note']}")
        print(f"Outcome: {state['outcome']}" if "outcome" in state else "No outcome yet")


if __name__ == "__main__":
    run_example("State Machine: dispute lifecycle", HANDLERS, body,
                lambda p: p.add_argument("--diagram", action="store_true", help="print the graph as Mermaid"))
