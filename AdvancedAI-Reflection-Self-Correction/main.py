"""Ask a payments question and watch the SQL being corrected."""

from pathlib import Path

from reflection.database import PaymentsDatabase
from reflection.offline import HANDLERS
from reflection.workflow import SelfCorrectingAnalyst

from agentkit.cli import heading, run_example

QUESTION = "Which three merchants had the highest card spend in November 2026?"


def body(llm, args):
    db = PaymentsDatabase(Path(__file__).parent / "data/payments.sql")
    answer = SelfCorrectingAnalyst(llm, db).ask(args.question)
    print(f"\nQuestion: {answer.question}")
    for number, attempt in enumerate(answer.attempts, start=1):
        heading(f"Attempt {number}: {attempt.change_made}")
        print(attempt.sql)
        if attempt.error:
            print(f"  database error: {attempt.error}")
        for row in attempt.rows or []:
            print(f"  {row}")
        for problem in attempt.problems:
            print(f"  critique: {problem}")
    print("\nAccepted." if answer.accepted else "\nNot accepted: a person should review this question.")


if __name__ == "__main__":
    run_example("Reflection: self-correcting SQL analyst", HANDLERS, body,
                lambda p: p.add_argument("--question", default=QUESTION))
