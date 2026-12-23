"""Simulated transformations built from a small slang dictionary."""

import re

from agentkit import LLMRequest

OFFICIAL = {
    "net is crawling": "mobile data speed reduced",
    "talk time": "prepaid balance",
    "vanished": "deducted",
    "keep my number": "mobile number portability",
    "switch to you": "port in",
    "phone abroad": "international roaming",
    "new sim": "sim replacement",
    "swap": "replacement",
    "eats up": "usage charges",
}


def _official(text: str) -> str:
    text = text.lower()
    for slang, term in OFFICIAL.items():
        text = text.replace(slang, term)
    return text


def rewrite(request: LLMRequest) -> dict:
    return {"queries": [_official(request.tag("question"))]}


def multi_query(request: LLMRequest) -> dict:
    question = request.tag("question")
    terms = [term for slang, term in OFFICIAL.items() if slang in question.lower()]
    return {"queries": [_official(question), " ".join(terms), f"{' '.join(terms)} help"]}


def decompose(request: LLMRequest) -> dict:
    parts = re.split(r"\band\b", request.tag("question"))
    return {"queries": [_official(p).strip(" ?") for p in parts]}


def hyde(request: LLMRequest) -> dict:
    return {"queries": [f"Customers can manage {_official(request.tag('question'))} in the app."]}


HANDLERS = {"rewrite": rewrite, "multi_query": multi_query, "decompose": decompose, "hyde": hyde}
