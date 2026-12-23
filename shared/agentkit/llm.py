"""One interface, two implementations: the real Claude API and an offline simulator.

Workflows depend only on ``LLMClient``. That is what makes them testable: the
control flow you see offline is the same control flow that runs against Claude.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from html import escape, unescape
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ValidationError

from agentkit.config import Settings
from agentkit.errors import LLMError, LLMRefusalError, LLMTruncatedError
from agentkit.trace import CallRecord, Trace

Tier = Literal["fast", "balanced", "deep"]
T = TypeVar("T", bound=BaseModel)

# Cheap steps get low effort; hard judgement gets more thinking.
EFFORT = {"fast": "low", "balanced": "medium", "deep": "high"}


def xml(tag: str, value: Any) -> str:
    """Wrap data in a tag so the model can tell data from instructions.

    The value is escaped, so text typed by a customer cannot close the tag early.
    """
    if isinstance(value, BaseModel):
        value = value.model_dump_json(indent=1)
    elif not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, indent=1, default=str)
    return f"<{tag}>\n{escape(value, quote=False)}\n</{tag}>"


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    input: dict[str, Any]


@dataclass
class LLMRequest:
    task: str  # a short label, e.g. "draft_letter"; used in traces and by the simulator
    system: str
    messages: list[dict[str, Any]]
    tier: Tier = "balanced"
    schema: type[BaseModel] | None = None
    tools: list[dict[str, Any]] | None = None
    max_tokens: int = 8000

    # Helpers below are used by the offline simulators to read a prompt.
    def user_text(self) -> str:
        parts = [m["content"] for m in self.messages if isinstance(m["content"], str)]
        return "\n".join(parts)

    def tag(self, name: str, default: str = "") -> str:
        found = re.findall(rf"<{name}>\n(.*?)\n</{name}>", self.user_text(), flags=re.DOTALL)
        return unescape(found[-1]) if found else default

    def tag_json(self, name: str) -> Any:
        return json.loads(self.tag(name, "null"))

    def tool_results(self) -> list[tuple[str, dict[str, Any], str]]:
        """Every finished tool call so far as (tool name, input, result text)."""
        calls: dict[str, dict[str, Any]] = {}
        results = []
        for message in self.messages:
            if isinstance(message["content"], str):
                continue
            for block in message["content"]:
                if block["type"] == "tool_use":
                    calls[block["id"]] = block
                elif block["type"] == "tool_result":
                    call = calls[block["tool_use_id"]]
                    results.append((call["name"], call["input"], block["content"]))
        return results


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    content: list[Any] = field(default_factory=list)  # raw blocks; send back unchanged in tool loops
    stop_reason: str = "end_turn"
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0


class LLMClient(ABC):
    def __init__(self, settings: Settings, trace: Trace | None = None) -> None:
        self.settings = settings
        self.trace = trace or Trace()

    @abstractmethod
    def _send(self, request: LLMRequest) -> LLMResponse: ...

    def complete(
        self,
        *,
        task: str,
        system: str,
        user: str | None = None,
        messages: list[dict[str, Any]] | None = None,
        tier: Tier = "balanced",
        tools: list[dict[str, Any]] | None = None,
        schema: type[BaseModel] | None = None,
    ) -> LLMResponse:
        if (user is None) == (messages is None):
            raise ValueError("Pass exactly one of user or messages")
        request = LLMRequest(
            task=task,
            system=system,
            messages=messages if messages is not None else [{"role": "user", "content": user}],
            tier=tier,
            schema=schema,
            tools=tools,
            max_tokens=self.settings.max_tokens,
        )
        started = time.perf_counter()
        response = self._send(request)
        self.trace.add(
            CallRecord(
                task, response.model, response.input_tokens, response.output_tokens,
                time.perf_counter() - started,
            )
        )
        return response

    def text(self, **kwargs: Any) -> str:
        """Ask for prose."""
        text = self.complete(**kwargs).text.strip()
        if not text:
            raise LLMError(f"Empty answer for task {kwargs.get('task')!r}")
        return text

    def json(self, *, schema: type[T], **kwargs: Any) -> T:
        """Ask for data. The reply is validated, so callers never touch raw JSON."""
        response = self.complete(schema=schema, **kwargs)
        try:
            return schema.model_validate_json(response.text)
        except ValidationError as exc:
            raise LLMError(f"Task {kwargs.get('task')!r} returned invalid data: {exc}") from exc


class AnthropicClient(LLMClient):
    """Calls Claude through the official SDK.

    Three things here follow the rules of current Claude models:
    * no temperature and no forced tool_choice, because current models reject them;
    * thinking tokens count toward max_tokens, so the limit is generous;
    * structured data uses output_config.format, not "please reply in JSON".
    """

    def __init__(self, settings: Settings, trace: Trace | None = None, http_client: Any = None):
        super().__init__(settings, trace)
        import anthropic  # imported here so offline mode never needs it

        self._sdk = anthropic
        self._client = anthropic.Anthropic(
            api_key=settings.api_key,
            timeout=settings.timeout_seconds,
            max_retries=3,  # the SDK retries 429, 5xx and network errors with backoff
            http_client=http_client,
        )

    def _send(self, request: LLMRequest) -> LLMResponse:
        output_config: dict[str, Any] = {"effort": EFFORT[request.tier]}
        if request.schema is not None:
            output_config["format"] = {
                "type": "json_schema",
                "schema": self._sdk.transform_schema(request.schema),
            }
        kwargs: dict[str, Any] = {
            "model": self.settings.models[request.tier],
            "max_tokens": request.max_tokens,
            "system": request.system,
            "messages": request.messages,
            "output_config": output_config,
        }
        if request.tools:
            kwargs["tools"] = request.tools
        try:
            message = self._client.messages.create(**kwargs)
        except self._sdk.APIError as exc:
            raise LLMError(f"Claude API call failed for task {request.task!r}: {exc}") from exc

        if message.stop_reason == "max_tokens":
            raise LLMTruncatedError(f"Task {request.task!r} ran out of max_tokens")
        if message.stop_reason == "refusal":
            raise LLMRefusalError(f"Claude declined task {request.task!r}")
        if message.stop_reason not in {"end_turn", "tool_use", "stop_sequence"}:
            raise LLMError(f"Task {request.task!r} stopped early: {message.stop_reason}")

        texts = [b.text for b in message.content if b.type == "text"]
        return LLMResponse(
            # With a schema, the JSON is the last text block.
            text=(texts[-1] if texts else "") if request.schema else "".join(texts),
            tool_calls=[
                ToolCall(b.id, b.name, dict(b.input)) for b in message.content if b.type == "tool_use"
            ],
            content=list(message.content),
            stop_reason=message.stop_reason,
            model=message.model,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
        )


Handler = Callable[[LLMRequest], Any]


def use_tools(*calls: tuple[str, dict[str, Any]]) -> list[ToolCall]:
    """For simulators: reply with tool calls instead of text."""
    return [ToolCall(f"call_{uuid.uuid4().hex[:8]}", name, args) for name, args in calls]


class OfflineClient(LLMClient):
    """A rule-based stand-in for Claude.

    Each example supplies one small function per task. It proves the workflow's
    control flow (gates, loops, retries, limits). It does NOT show how good
    Claude's answers are; use live mode for that.
    """

    def __init__(self, handlers: dict[str, Handler], settings: Settings | None = None,
                 trace: Trace | None = None) -> None:
        super().__init__(settings or Settings(mode="offline"), trace)
        self.handlers = handlers

    def _send(self, request: LLMRequest) -> LLMResponse:
        if request.task not in self.handlers:
            raise LLMError(f"No offline handler for task {request.task!r}")
        reply = self.handlers[request.task](request)
        response = LLMResponse(model="offline-simulator")
        if isinstance(reply, list) and reply and isinstance(reply[0], ToolCall):
            response.tool_calls = reply
            response.stop_reason = "tool_use"
            response.content = [
                {"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in reply
            ]
        else:
            if isinstance(reply, BaseModel):
                reply = reply.model_dump_json()
            elif not isinstance(reply, str):
                reply = json.dumps(reply, ensure_ascii=False)
            response.text = reply
            response.content = [{"type": "text", "text": reply}]
        return response


def create_client(handlers: dict[str, Handler], mode: str | None = None) -> LLMClient:
    settings = Settings.from_env(mode)
    if settings.mode == "live":
        return AnthropicClient(settings)
    return OfflineClient(handlers, settings)
