"""Simulated agents: each starts from its own view, then moves toward the others."""

from agentkit import LLMRequest


def _others(request, me):
    board = request.tag_json("board")
    if not board:
        return None
    last = max(p["round"] for p in board)
    return {p["agent"]: p["position"]["limit_inr"] for p in board if p["round"] == last}


def _position(limit, argument, stance="approve"):
    return {"stance": stance, "limit_inr": int(round(limit, -4)), "argument": argument}


def risk(request: LLMRequest) -> dict:
    app, seen = request.tag_json("application"), _others(request, "risk")
    safe = app["monthly_income_inr"] * (2.5 if app["missed_payments_12m"] == 0 else 0.5)
    if not seen:
        stance = "reject" if safe < app["current_limit_inr"] else "approve"
        return _position(safe, f"{app['missed_payments_12m']} missed payments in 12 months supports this much.", stance)
    if app["missed_payments_12m"]:
        return _position(safe, "Recent missed payments mean I cannot support an increase.", "reject")
    return _position((seen["risk"] + seen["customer"]) / 2, "The spend history is good evidence, so I can move up.")


def customer(request: LLMRequest) -> dict:
    app, seen = request.tag_json("application"), _others(request, "customer")
    if not seen:
        return _position(app["requested_limit_inr"], f"Uses {app['utilisation_pct']}% of the limit and pays on time.")
    if app["missed_payments_12m"]:
        return _position(app["requested_limit_inr"], "The customer's income still supports the request.")
    return _position((seen["risk"] + seen["customer"]) / 2, "A step up now and a review in six months is fair.")


def compliance(request: LLMRequest) -> dict:
    app, seen = request.tag_json("application"), _others(request, "compliance")
    if not app["income_proof_verified"]:
        return _position(0, "Income proof is not verified, so policy does not allow an increase.", "reject")
    cap = app["monthly_income_inr"] * 4
    middle = (seen["risk"] + seen["customer"]) / 2 if seen else cap
    return _position(min(cap, middle), "Income proof is verified and the amount is inside the policy cap.")


HANDLERS = {"agent_risk": risk, "agent_customer": customer, "agent_compliance": compliance}
