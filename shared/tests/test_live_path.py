"""Runs all 18 examples through the REAL AnthropicClient against a fake API server.

The fake server checks each request the way the current API does, then lets the
example's simulator write the answer. This proves that live mode builds valid
requests in every example. It says nothing about the quality of Claude's answers.
"""

import json
import runpy
import sys
import threading
from pathlib import Path

import httpx2 as httpx
import pytest

from agentkit import LLMRequest, Settings, ToolCall
from agentkit.llm import AnthropicClient, OfflineClient

ROOT = Path(__file__).parents[2]
EXAMPLES = sorted(p.parent for p in ROOT.glob("*/main.py"))


def assert_strict(schema: dict) -> None:
    """Structured outputs need every object closed."""
    if schema.get("type") == "object":
        assert schema["additionalProperties"] is False
    for value in schema.values():
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, dict):
                assert_strict(child)


class FakeApiClient(AnthropicClient):
    def __init__(self, handlers):
        self.simulator = OfflineClient(handlers)
        self.local = threading.local()
        super().__init__(Settings(mode="live", api_key="test"),
                         http_client=httpx.Client(transport=httpx.MockTransport(self.respond)))

    def _send(self, request):
        self.local.task = request.task
        return super()._send(request)

    def respond(self, http_request):
        body = json.loads(http_request.content)
        assert not {"temperature", "top_p", "top_k", "tool_choice"} & body.keys()
        assert body["messages"][-1]["role"] == "user"
        if "format" in body["output_config"]:
            assert_strict(body["output_config"]["format"]["schema"])
        for tool in body.get("tools", []):
            assert tool["description"] and tool["input_schema"]["type"] == "object"

        reply = self.simulator.handlers[self.local.task](
            LLMRequest(self.local.task, body["system"], body["messages"]))
        if isinstance(reply, list) and isinstance(reply[0], ToolCall):
            content = [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in reply]
            stop = "tool_use"
        else:
            text = reply if isinstance(reply, str) else json.dumps(reply)
            content, stop = [{"type": "text", "text": text}], "end_turn"
        return httpx.Response(200, json={
            "id": "msg", "type": "message", "role": "assistant", "model": body["model"],
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 500, "output_tokens": 50}})


def test_all_examples_are_present():
    assert len(EXAMPLES) == 18


@pytest.mark.parametrize("folder", EXAMPLES, ids=lambda p: p.name)
def test_example_runs_in_live_mode(folder, monkeypatch, capsys):
    monkeypatch.setattr("agentkit.cli.create_client", lambda handlers, mode: FakeApiClient(handlers))
    monkeypatch.setattr(sys, "argv", ["main.py"])
    runpy.run_path(str(folder / "main.py"), run_name="__main__")
    output = capsys.readouterr().out
    assert "[live mode]" in output and "estimated cost: $" in output
