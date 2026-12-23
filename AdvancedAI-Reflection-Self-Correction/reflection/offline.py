"""Simulated analyst that makes two realistic mistakes, then fixes each from feedback."""

from agentkit import LLMRequest

QUERY = ("SELECT merchant, SUM({column}) AS total_inr FROM transactions "
         "WHERE txn_date LIKE '2026-11-%'{status} GROUP BY merchant ORDER BY total_inr DESC LIMIT 3")


def write_sql(request: LLMRequest) -> dict:
    attempts = request.tag_json("attempts")
    column, status, change = "amount", "", "first attempt"
    if attempts:
        column, change = "amount_inr", "Used the real column name amount_inr"
    if attempts and attempts[-1]["problems"]:
        status, change = " AND status = 'SETTLED'", "Counted settled payments only"
    return {"sql": QUERY.format(column=column, status=status), "change_made": change}


def critique(request: LLMRequest) -> dict:
    if "SETTLED" in request.tag("sql"):
        return {"problems": []}
    return {"problems": ["REVERSED and DECLINED rows are included, so spend is overstated"]}


HANDLERS = {"write_sql": write_sql, "critique": critique}
