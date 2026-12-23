from semantic_caching.cache import Scope, SemanticCache
from semantic_caching.offline import HANDLERS
from semantic_caching.workflow import PLAN_NAMES, SYNONYMS, CachedAssistant

from agentkit.llm import OfflineClient
from agentkit.retrieval import LocalEmbedder

SCOPE = Scope("en", "v1", "p1")


def assistant(scope=SCOPE, cache=None):
    a = CachedAssistant(OfflineClient(HANDLERS), scope)
    if cache:
        a.cache = cache
    return a


def test_same_meaning_is_a_hit():
    a = assistant()
    a.ask("What is the cost of the Infinity 799 plan?")
    assert a.ask("Price of Infinity 799 plan?").source == "cache"
    assert len(a.llm.trace.calls) == 1


def test_a_different_plan_is_never_a_hit():
    a = assistant()
    a.cache.threshold = 0.5  # even with a careless threshold
    a.ask("What is the cost of the Infinity 799 plan?")
    reply = a.ask("What is the cost of the Infinity 999 plan?")
    assert reply.source == "model" and "999" in reply.answer and "differs" in reply.note


def test_personal_questions_are_neither_read_from_nor_saved_to_the_cache():
    a = assistant()
    a.ask("What is my bill?")
    assert a.ask("What is my bill?").source == "bypass"


def test_entries_expire():
    now = [0.0]
    cache = SemanticCache(LocalEmbedder(SYNONYMS), names=PLAN_NAMES, ttl_seconds=60, clock=lambda: now[0])
    a = assistant(cache=cache)
    a.ask("How to activate roaming?")
    now[0] = 61
    assert a.ask("How to activate roaming?").source == "model"


def test_new_knowledge_version_ignores_old_answers():
    first = assistant()
    first.ask("How to activate roaming?")
    second = assistant(Scope("en", "v2", "p1"), first.cache)
    assert second.ask("How to activate roaming?").source == "model"
