from pathlib import Path

import pytest
from map_reduce.offline import HANDLERS, map_one
from map_reduce.workflow import ComplaintAnalysis

from agentkit import LLMError
from agentkit.cli import read_json
from agentkit.llm import OfflineClient

COMPLAINTS = read_json(Path(__file__).parents[1] / "data/complaints.json")


def test_every_complaint_is_counted_once():
    report = ComplaintAnalysis(OfflineClient(HANDLERS)).run(COMPLAINTS)
    assert sum(t.count for t in report.themes) == report.processed == len(COMPLAINTS)
    assert report.themes[0].theme == "billing_error"


def test_large_groups_are_reduced_in_batches():
    llm = OfflineClient(HANDLERS)
    ComplaintAnalysis(llm, batch_size=5).run([{"id": str(i), "text": f"fee {i}"} for i in range(12)])
    assert llm.trace.tasks.count("reduce") == 4  # 12 -> 3 -> 1


def test_one_bad_document_is_reported_and_the_rest_continue():
    def flaky(request):
        if "EMI" in request.tag("complaint"):
            raise LLMError("bad document")
        return map_one(request)
    report = ComplaintAnalysis(OfflineClient({**HANDLERS, "map": flaky})).run(COMPLAINTS)
    assert report.failed_ids == ["K03"] and report.processed == 15


def test_checkpoint_avoids_paying_twice(tmp_path):
    path = tmp_path / "done.jsonl"
    ComplaintAnalysis(OfflineClient(HANDLERS), checkpoint=path).run(COMPLAINTS)
    llm = OfflineClient(HANDLERS)
    ComplaintAnalysis(llm, checkpoint=path).run(COMPLAINTS)
    assert "map" not in llm.trace.tasks


def test_total_failure_is_an_error():
    def broken(_):
        raise LLMError("down")
    with pytest.raises(LLMError, match="Every map call failed"):
        ComplaintAnalysis(OfflineClient({**HANDLERS, "map": broken})).run(COMPLAINTS)


def test_batch_size_of_one_is_refused():
    with pytest.raises(ValueError, match="at least 2"):
        ComplaintAnalysis(OfflineClient(HANDLERS), batch_size=1)
