"""Send a stream of questions through the cache and see which ones reach the model."""

from pathlib import Path

from semantic_caching.cache import Scope
from semantic_caching.offline import HANDLERS
from semantic_caching.workflow import CachedAssistant

from agentkit.cli import read_json, run_example


def body(llm, args):
    assistant = CachedAssistant(llm, Scope("en", knowledge_version="2026-12", prompt_version="1"))
    print(f"\n{'SOURCE':<8} {'SIM':>4}  QUESTION")
    questions = read_json(Path(__file__).parent / "data/questions.json")
    for question in questions:
        r = assistant.ask(question)
        print(f"{r.source:<8} {r.similarity:>4.2f}  {question}\n               {r.note}")
    print(f"\nServed from cache: {assistant.stats['cache']} of {len(questions)} questions")


if __name__ == "__main__":
    run_example("Semantic Caching: plan questions", HANDLERS, body)
