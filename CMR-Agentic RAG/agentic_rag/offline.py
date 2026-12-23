"""Simulated researcher for lounge questions. Each query uses what the last search found."""

import re

from agentkit import LLMRequest


def decide(request: LLMRequest) -> dict:
    question, evidence = request.tag("question").lower(), request.tag_json("evidence")
    tried = len(request.tag_json("searches"))
    if "lounge" not in question:
        if tried:
            return _step("give_up", "none", "", "")
        return _step("search", "policies", request.tag("question"), "a matching rule")
    product = evidence.get("customer_record#card_product")
    if not product:
        return _step("search", "customer_record", "card_product", "which card the customer has")
    if not any(k.startswith("lounge") for k in evidence):
        return _step("search", "policies", f"{product.split(' = ')[1]} lounge access spend", "the lounge rule")
    if "customer_record#spend_last_quarter_inr" not in evidence:
        return _step("search", "customer_record", "spend_last_quarter_inr", "whether the spend rule is met")
    return _step("answer", "none", "", "")


def _step(action, source, query, missing):
    return {"action": action, "source": source, "query": query, "missing": missing}


def grade(request: LLMRequest) -> dict:
    results = request.tag_json("results")
    if results[0]["id"].startswith("customer_record"):
        return {"relevant_ids": [r["id"] for r in results]}
    query_words = set(re.findall(r"[a-z]+", request.tag("looking_for").lower()))
    return {"relevant_ids": [r["id"] for r in results
                             if "lounge" in query_words and r["id"] == "lounge#platinum-lounge-access"]}


def answer(request: LLMRequest) -> dict:
    evidence = request.tag_json("evidence")
    spend = int(re.search(r"= (\d+)", evidence["customer_record#spend_last_quarter_inr"]).group(1))
    rule = next(k for k in evidence if k.startswith("lounge"))
    needed = int(re.search(r"INR ([\d,]+)", evidence[rule]).group(1).replace(",", ""))
    verdict = "Yes, you have" if spend >= needed else "Not this quarter: you do not have"
    return {"answer": f"{verdict} lounge access. The rule needs INR {needed:,} of spend in the last "
                      f"quarter, and you spent INR {spend:,}.",
            "citations": [rule, "customer_record#spend_last_quarter_inr"]}


HANDLERS = {"decide": decide, "grade": grade, "answer": answer}
