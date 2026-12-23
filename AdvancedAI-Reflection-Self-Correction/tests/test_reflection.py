from pathlib import Path

import pytest
from reflection.database import PaymentsDatabase, QueryError
from reflection.offline import HANDLERS
from reflection.workflow import SelfCorrectingAnalyst

from agentkit.llm import OfflineClient


@pytest.fixture
def db():
    return PaymentsDatabase(Path(__file__).parents[1] / "data/payments.sql")


def test_error_then_logic_mistake_are_both_corrected(db):
    answer = SelfCorrectingAnalyst(OfflineClient(HANDLERS), db).ask("Top merchants in November?")
    first, second, third = answer.attempts
    assert "no such column" in first.error
    assert second.problems and second.rows[0]["merchant"] == "GadgetWorld"
    assert not third.problems
    assert answer.rows[0] == {"merchant": "IndiRail", "total_inr": 9300.0}


def test_unaccepted_answer_is_not_returned(db):
    llm = OfflineClient({**HANDLERS, "critique": lambda r: {"problems": ["still wrong"]}})
    answer = SelfCorrectingAnalyst(llm, db, max_attempts=3).ask("q")
    assert not answer.accepted and answer.rows is None and len(answer.attempts) == 3


@pytest.mark.parametrize("sql", [
    "DELETE FROM transactions",
    "DROP TABLE transactions",
    "SELECT 1; DELETE FROM transactions",
    "ATTACH DATABASE 'x.db' AS x",
    "SELECT COUNT(*) FROM " + ", ".join(f"transactions t{i}" for i in range(9)),  # 40 million rows
])
def test_sandbox_blocks_writes_and_runaway_queries(db, sql):
    with pytest.raises(QueryError):
        db.query(sql)
    assert db.query("SELECT COUNT(*) AS n FROM transactions") == [{"n": 7}]
