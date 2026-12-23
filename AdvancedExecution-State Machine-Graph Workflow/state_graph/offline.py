"""Simulated triage and assessment."""

from agentkit import LLMRequest


def triage(request: LLMRequest) -> dict:
    text = request.tag("statement").lower()
    reason = ("unauthorised" if "did not make" in text else
              "not_received" if "never arrived" in text else "other")
    return {"reason": reason}


def assess(request: LLMRequest) -> dict:
    evidence = request.tag("evidence").lower()
    if "declaration" in evidence or "merchant admits" in evidence:
        return {"support": "strong", "note": "The document settles the claim."}
    if "screenshot" in evidence:
        return {"support": "weak", "note": "A screenshot alone does not prove non-delivery."}
    return {"support": "none", "note": "The evidence is not about this payment."}


HANDLERS = {"triage": triage, "assess": assess}
