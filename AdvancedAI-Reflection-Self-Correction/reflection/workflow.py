"""write SQL -> run it -> if it fails, reflect on the error
                       -> if it runs, critique the result -> revise or accept

Two kinds of feedback are used. A database error is hard evidence. The critique
is the model's opinion, useful for mistakes that run without an error.
"""

from pydantic import BaseModel, Field

from agentkit import LLMClient, xml
from reflection.database import PaymentsDatabase, QueryError

WRITE = """You write one SQLite SELECT query that answers the question using the schema.
If earlier attempts are given, read what went wrong and fix that cause. Return only SQL in the sql field."""

CRITIQUE = """You review a SQL query against the question and schema. The query ran without error, but
check its meaning: right filters, right statuses, right dates, no double counting.
List only real problems. An empty list means the answer can be used."""


class Draft(BaseModel):
    sql: str
    change_made: str = Field(description="What was fixed since the last attempt, or 'first attempt'")


class Critique(BaseModel):
    problems: list[str]


class Attempt(BaseModel):
    sql: str
    change_made: str
    error: str | None = None
    rows: list[dict] | None = None
    problems: list[str] = []


class Answer(BaseModel):
    question: str
    accepted: bool
    rows: list[dict] | None
    attempts: list[Attempt]


class SelfCorrectingAnalyst:
    def __init__(self, llm: LLMClient, db: PaymentsDatabase, max_attempts: int = 4) -> None:
        self.llm, self.db, self.max_attempts = llm, db, max_attempts

    def ask(self, question: str) -> Answer:
        attempts: list[Attempt] = []
        context = xml("question", question) + "\n" + xml("schema", self.db.schema_sql)
        for _ in range(self.max_attempts):
            draft = self.llm.json(
                task="write_sql", tier="balanced", schema=Draft, system=WRITE,
                user=context + "\n" + xml("attempts", [a.model_dump() for a in attempts]))
            attempt = Attempt(sql=draft.sql, change_made=draft.change_made)
            attempts.append(attempt)
            try:
                attempt.rows = self.db.query(draft.sql)
            except QueryError as exc:
                attempt.error = str(exc)
                continue
            review = self.llm.json(
                task="critique", tier="deep", schema=Critique, system=CRITIQUE,
                user="\n".join([context, xml("sql", draft.sql), xml("rows", attempt.rows)]))
            attempt.problems = review.problems
            if not review.problems:
                return Answer(question=question, accepted=True, rows=attempt.rows, attempts=attempts)
        # Say so plainly instead of returning a number nobody has accepted.
        return Answer(question=question, accepted=False, rows=None, attempts=attempts)
