"""Run the dispute chain on both sample cases, or on one file you choose."""

from pathlib import Path

from prompt_chaining.models import DisputeCase
from prompt_chaining.offline import HANDLERS
from prompt_chaining.workflow import DisputeChain

from agentkit.cli import heading, read_json, run_example

DATA = Path(__file__).parent / "data"


def body(llm, args):
    files = [Path(args.input)] if args.input else sorted(DATA.glob("*.json"), reverse=True)
    for file in files:
        case = DisputeCase.model_validate(read_json(file))
        result = DisputeChain(llm).run(case)
        heading(f"{case.case_id}: {result.status}")
        if result.status == "stopped":
            print(f"Stopped at {result.stopped_at}")
            for problem in result.problems:
                print(f"  - {problem}")
        else:
            print(result.letter)
    print("\nSteps run:", " -> ".join(llm.trace.tasks))


if __name__ == "__main__":
    run_example("Prompt Chaining: card dispute letter", HANDLERS, body,
                lambda p: p.add_argument("--input", help="path to a dispute JSON file"))
