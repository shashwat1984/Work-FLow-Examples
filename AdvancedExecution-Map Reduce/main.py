"""Analyse a set of complaints. Use --checkpoint to resume after an interruption."""

from pathlib import Path

from map_reduce.offline import HANDLERS
from map_reduce.workflow import ComplaintAnalysis

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    complaints = read_json(args.input)
    checkpoint = Path(args.checkpoint) if args.checkpoint else None
    report = ComplaintAnalysis(llm, workers=args.workers, checkpoint=checkpoint).run(complaints)
    heading(f"{report.processed} complaints processed, {len(report.failed_ids)} failed")
    for t in report.themes:
        print(f"  {t.theme:<15} {t.count:>2}  severity {t.average_severity}  {t.root_problem}")
    print(f"\n{report.summary}")
    calls = llm.trace.tasks
    print(f"\nCalls: map {calls.count('map')}, reduce {calls.count('reduce')}, report {calls.count('report')}")


def arguments(parser):
    parser.add_argument("--input", default=Path(__file__).parent / "data/complaints.json")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--checkpoint", help="file that stores finished map results (.jsonl)")


if __name__ == "__main__":
    run_example("Map-Reduce: complaint analysis", HANDLERS, body, arguments)
