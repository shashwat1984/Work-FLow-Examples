"""generate -> evaluate (code checks + model rubric) -> feed back -> generate ...

Stops when the text passes, when scores stop improving, or at the attempt limit.
Always returns the best attempt, which is not always the last one.
"""

from agentkit import LLMClient, xml
from evaluator_optimizer.models import Attempt, Evaluation, Incident, OptimiserResult

SMS_LIMIT = 300

GENERATE = f"""You write service outage SMS messages for a telecom operator.
Use only the incident facts. At most {SMS_LIMIT} characters. Include the reference and expected fix time.
If feedback is given, revise the previous text to resolve every point."""

EVALUATE = """You are a strict editor who did not write this text. Score clarity and empathy from 1 to 5.
4 means ready to send. Give feedback only for scores under 4, and make it specific."""


def check_rules(incident: Incident, text: str) -> list[str]:
    """Rules with a right answer are checked by code, not by the evaluator model."""
    problems = []
    if len(text) > SMS_LIMIT:
        problems.append(f"Shorten to {SMS_LIMIT} characters (now {len(text)})")
    if incident.reference not in text:
        problems.append(f"Include the reference {incident.reference}")
    if incident.expected_fix not in text:
        problems.append(f"Include the expected fix time: {incident.expected_fix}")
    return problems


class OutageNoticeOptimiser:
    def __init__(self, llm: LLMClient, max_attempts: int = 4, pass_score: int = 4) -> None:
        self.llm, self.max_attempts, self.pass_score = llm, max_attempts, pass_score

    def run(self, incident: Incident) -> OptimiserResult:
        attempts: list[Attempt] = []
        text, feedback = "", []
        stop_reason = "attempt limit reached"
        for number in range(1, self.max_attempts + 1):
            text = self.llm.text(
                task="generate", tier="balanced", system=GENERATE,
                user="\n".join([xml("incident", incident), xml("previous_text", text),
                                xml("feedback", feedback)]))
            attempt = self._evaluate(number, incident, text)
            attempts.append(attempt)
            feedback = attempt.feedback
            if attempt.passed:
                stop_reason = "passed"
                break
            if number >= 3 and attempt.score <= attempts[-2].score <= attempts[-3].score:
                stop_reason = "no improvement in two attempts"
                break
        best = max(attempts, key=lambda a: (a.passed, a.score, -a.number))
        return OptimiserResult(best=best, attempts=attempts, stop_reason=stop_reason)

    def _evaluate(self, number: int, incident: Incident, text: str) -> Attempt:
        rule_problems = check_rules(incident, text)
        review = self.llm.json(task="evaluate", tier="deep", schema=Evaluation, system=EVALUATE,
                               user=xml("incident", incident) + "\n" + xml("text", text))
        passed = not rule_problems and min(review.clarity, review.empathy) >= self.pass_score
        score = (review.clarity + review.empathy) / 2 - len(rule_problems)
        return Attempt(number=number, text=text, score=score, passed=passed,
                       feedback=rule_problems + review.feedback)
