import pytest
from routing.offline import HANDLERS
from routing.workflow import Router

from agentkit import LLMError
from agentkit.llm import OfflineClient


@pytest.mark.parametrize(("message", "route", "decided_by"), [
    ("I was charged twice on my bill", "billing", "model"),
    ("My broadband is slow", "technical", "model"),
    ("Where is the store?", "general", "model"),
    ("Is this OTP call a scam?", "fraud", "model"),
    ("hello??", "human", "fallback"),
])
def test_routes(message, route, decided_by):
    result = Router(OfflineClient(HANDLERS)).handle(message)
    assert (result.route, result.decided_by) == (route, decided_by)


def test_fraud_rule_needs_no_model_call():
    llm = OfflineClient(HANDLERS)
    assert Router(llm).handle("My card was stolen").route == "fraud"
    assert llm.trace.calls == []


def test_two_topics_go_to_a_person():
    assert Router(OfflineClient(HANDLERS)).handle("Bill wrong, network down").route == "human"


def test_classifier_failure_still_reaches_a_person():
    def broken(_):
        raise LLMError("timeout")
    assert Router(OfflineClient({"classify": broken})).handle("My bill").route == "human"
