import time
from pathlib import Path

import pytest
from parallelization.offline import HANDLERS, SIMULATED_LATENCY
from parallelization.workflow import MerchantOnboarding

from agentkit import LLMError
from agentkit.cli import read_json
from agentkit.llm import OfflineClient

MERCHANTS = read_json(Path(__file__).parents[1] / "data/merchants.json")


@pytest.mark.parametrize(("index", "expected"), [
    (0, "approve"), (1, "decline_recommended"), (2, "manual_review")])
def test_decisions(index, expected):
    assert MerchantOnboarding(OfflineClient(HANDLERS)).run(MERCHANTS[index]).overall == expected


def test_calls_really_overlap():
    started = time.perf_counter()
    MerchantOnboarding(OfflineClient(HANDLERS)).run(MERCHANTS[0])
    assert time.perf_counter() - started < 7 * SIMULATED_LATENCY * 0.7


def test_one_failed_reviewer_means_manual_review_not_a_crash():
    def broken(_):
        raise LLMError("timeout")
    result = MerchantOnboarding(OfflineClient({**HANDLERS, "review_website": broken})).run(MERCHANTS[0])
    assert result.overall == "manual_review"
    assert result.failed_sections == ["website"]
    assert len(result.sections) == 3
