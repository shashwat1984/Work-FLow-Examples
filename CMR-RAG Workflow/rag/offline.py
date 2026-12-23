"""Simulated answerer: quotes the sentence that shares most words with the question."""

import re

from agentkit import LLMRequest
from agentkit.retrieval import tokenize
from rag.workflow import SYNONYMS


def _terms(text: str) -> set[str]:
    words = " ".join(SYNONYMS.get(w, w) for w in re.findall(r"\w+", text.lower()))
    return set(tokenize(words))


def answer(request: LLMRequest) -> dict:
    question = _terms(request.tag("question"))
    best = (0, "", "")
    for passage in request.tag_json("passages"):
        for sentence in re.split(r"(?<=\.)\s+", passage["text"].replace("\n", " ")):
            score = len(question & _terms(passage["title"] + " " + sentence))
            if score > best[0]:
                best = (score, sentence, passage["id"])
    if best[0] < 2:
        return {"answered": False, "answer": "The card policies do not cover this.", "citations": []}
    return {"answered": True, "answer": best[1], "citations": [best[2]]}


HANDLERS = {"answer": answer}
