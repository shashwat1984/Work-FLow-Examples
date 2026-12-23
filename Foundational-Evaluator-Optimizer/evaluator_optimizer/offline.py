"""Simulated writer and editor. The writer fixes only what the feedback asks for."""

from agentkit import LLMRequest


def generate(request: LLMRequest) -> str:
    i = request.tag_json("incident")
    text, feedback = request.tag("previous_text"), " ".join(request.tag_json("feedback"))
    if not text:
        return f"{i['service']} degradation detected in {i['area']} since {i['started']}. Engineers engaged."
    if "plain words" in feedback:
        text = f"{i['service']} is not working in {i['area']} since {i['started']}."
    if "reference" in feedback:
        text += f" Ref {i['reference']}."
    if "expected fix" in feedback:
        text += f" We expect to fix it by {i['expected_fix']}."
    if "apology" in feedback:
        text = f"We are sorry: {text} Until then, {i['workaround']}."
    return text


def evaluate(request: LLMRequest) -> dict:
    text = request.tag("text")
    clear = "degradation" not in text
    kind = "sorry" in text
    feedback = []
    if not clear:
        feedback.append("Use plain words: say what is not working")
    elif not kind:  # like a real editor, it notices tone once the meaning is clear
        feedback.append("Add a short apology and tell the reader what to do meanwhile")
    return {"clarity": 5 if clear else 2, "empathy": 4 if kind else 2, "feedback": feedback}


HANDLERS = {"generate": generate, "evaluate": evaluate}
