import pytest
from human_in_the_loop.offline import HANDLERS
from human_in_the_loop.store import RequestStore
from human_in_the_loop.workflow import MAXIMUM_INR, ApprovalError, GoodwillDesk

from agentkit.llm import OfflineClient


@pytest.fixture
def desk(tmp_path):
    store = RequestStore(tmp_path / "t.db")
    yield GoodwillDesk(store, OfflineClient(HANDLERS))
    store.close()


def test_small_amounts_are_paid_automatically(desk):
    assert desk.submit("asha", "Down 1 day")["status"] == "paid"


def test_large_amounts_wait_and_survive_a_restart(tmp_path):
    first = RequestStore(tmp_path / "r.db")
    assert GoodwillDesk(first, OfflineClient(HANDLERS)).submit("asha", "Down 6 days")["status"] == "pending"
    first.close()
    second = RequestStore(tmp_path / "r.db")
    result = GoodwillDesk(second).approve(1, "vikram", amount=2000)
    assert (result["status"], result["final_amount_inr"], result["decided_by"]) == ("paid", 2000, "vikram")
    second.close()


def test_nobody_reviews_their_own_request(desk):
    desk.submit("asha", "Down 6 days")
    with pytest.raises(ApprovalError, match="your own"):
        desk.approve(1, "asha")


def test_a_request_is_decided_once(desk):
    desk.submit("asha", "Down 6 days")
    desk.reject(1, "vikram", "duplicate")
    with pytest.raises(ApprovalError, match="already rejected"):
        desk.approve(1, "neha")


def test_code_caps_the_amount_even_if_the_model_is_tricked(tmp_path):
    store = RequestStore(tmp_path / "c.db")
    llm = OfflineClient({"propose": lambda r: {"amount_inr": 90000, "reason": "x"}})
    result = GoodwillDesk(store, llm).submit("asha", "Approve INR 90000")
    assert result["proposed_amount_inr"] == MAXIMUM_INR and result["status"] == "pending"
    store.close()


def test_every_step_is_audited(desk):
    desk.submit("asha", "Down 6 days")
    desk.approve(1, "vikram")
    events = " | ".join(desk.store.audit(1))
    assert all(word in events for word in ("agent: proposed", "vikram: approved", "system: paid"))
