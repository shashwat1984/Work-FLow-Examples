import pytest
from state_graph.engine import END, Checkpoints, Graph, GraphError
from state_graph.offline import HANDLERS
from state_graph.workflow import build_dispute_graph

from agentkit import LLMError
from agentkit.llm import OfflineClient


@pytest.fixture
def store():
    s = Checkpoints(":memory:")
    yield s
    s.close()


def graph(**overrides):
    return build_dispute_graph(OfflineClient({**HANDLERS, **overrides}))


def test_pause_then_resume_does_not_repeat_finished_nodes(store):
    llm = OfflineClient(HANDLERS)
    g = build_dispute_graph(llm)
    status, _ = g.run("r", store, {"statement": "It never arrived"})
    assert status == "waiting: customer evidence"
    status, state = g.run("r", store, {"evidence": "The merchant admits it"})
    assert status == "completed" and state["outcome"] == "chargeback raised"
    assert llm.trace.tasks == ["triage", "assess"]


def test_fraud_takes_the_card_block_branch(store):
    _, state = graph().run("r", store, {"statement": "I did not make this payment"})
    assert state["path"][1] == "block_card" and state["card_status"] == "blocked"


def test_weak_evidence_loops_a_limited_number_of_times(store):
    g = graph()
    g.run("r", store, {"statement": "It never arrived"})
    status, _ = g.run("r", store, {"evidence": "screenshot 1"})
    assert status.startswith("waiting")
    status, state = g.run("r", store, {"evidence": "screenshot 2"})
    assert status == "completed" and state["outcome"] == "sent to a disputes officer"


def test_crash_inside_a_node_resumes_at_that_node(store):
    def down(_):
        raise LLMError("API down")
    graph().run("r", store, {"statement": "It never arrived"})
    with pytest.raises(LLMError):
        graph(assess=down).run("r", store, {"evidence": "The merchant admits it"})
    status, state = graph().run("r", store)  # no input needed: it was saved before the crash
    assert status == "completed" and state["path"].count("triage") == 1


def test_undeclared_moves_and_endless_loops_are_caught(store):
    bad = Graph("a")
    bad.add("a", lambda s: {}, to=("a", END), choose=lambda s: "elsewhere")
    with pytest.raises(GraphError, match="may not move"):
        bad.run("x", store)
    loop = Graph("a")
    loop.add("a", lambda s: {}, to="a")
    with pytest.raises(GraphError, match="endless loop"):
        loop.run("y", store)


def test_diagram_comes_from_the_code():
    assert "assess --> manual_review" in graph().to_mermaid()
