"""Watch an outage SMS improve from attempt to attempt."""

from pathlib import Path

from evaluator_optimizer.models import Incident
from evaluator_optimizer.offline import HANDLERS
from evaluator_optimizer.workflow import OutageNoticeOptimiser

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    incident = Incident.model_validate(read_json(Path(__file__).parent / "data/incident.json"))
    result = OutageNoticeOptimiser(llm, max_attempts=args.max_attempts).run(incident)
    for a in result.attempts:
        heading(f"Attempt {a.number}: score {a.score:g}, {'PASS' if a.passed else 'revise'}")
        print(a.text)
        for point in a.feedback:
            print(f"  feedback: {point}")
    print(f"\nStopped because: {result.stop_reason}. Best attempt: {result.best.number}")


if __name__ == "__main__":
    run_example("Evaluator-Optimizer: outage SMS", HANDLERS, body,
                lambda p: p.add_argument("--max-attempts", type=int, default=4))
