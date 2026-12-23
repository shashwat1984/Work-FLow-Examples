import pytest
from memory_augmented.offline import HANDLERS
from memory_augmented.store import MemoryStore
from memory_augmented.workflow import Conversation

from agentkit.llm import OfflineClient


@pytest.fixture
def store(tmp_path):
    s = MemoryStore(tmp_path / "m.db")
    yield s
    s.close()


def chat(store, customer="C1", **options):
    return Conversation(OfflineClient(HANDLERS), store, customer, **options)


def test_second_session_uses_facts_from_the_first(store):
    chat(store).say("I am travelling to Singapore")
    assert "Singapore" in chat(store).say("How do I switch on roaming?")


def test_new_fact_replaces_the_old_one(store):
    chat(store).say("I prefer Marathi")
    chat(store).say("I prefer Hindi")
    assert store.all("C1") == {"language preference": "Hindi"}


def test_card_number_is_refused_even_when_the_model_proposes_it(store):
    chat(store).say("My card number is 4111 1111 1111 1111")
    assert store.all("C1") == {}
    assert not store.save("C1", "secret", "my PIN is 1234")


def test_customers_are_isolated_and_can_be_forgotten(store):
    chat(store, "C1").say("I prefer Marathi")
    assert store.all("C2") == {}
    assert store.forget("C1") == 1 and store.all("C1") == {}


def test_old_turns_are_summarised_so_the_prompt_stays_small(store):
    conversation = chat(store, keep_turns=2)
    for _ in range(6):
        conversation.say("hello")
    assert len(conversation.recent) == 4 and "older messages" in conversation.summary


def test_large_memory_is_filtered_by_relevance(store):
    for n in range(10):
        store.save("C1", f"topic{n}", f"filler{n}")
    store.save("C1", "roaming", "travels to Singapore often")
    assert list(chat(store, recall_limit=3).recall("roaming in Singapore")) == ["roaming"]
