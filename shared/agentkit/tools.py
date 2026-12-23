"""Typed tools and the standard Claude tool-use loop."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from agentkit.llm import LLMClient, Tier, ToolCall


class ToolError(Exception):
    """Raise inside a tool to give the model a message it can act on."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_model: type[BaseModel]
    run: Callable[[Any], Any]


@dataclass(frozen=True)
class ToolStep:
    name: str
    input: dict[str, Any]
    output: str
    is_error: bool


@dataclass
class ToolRegistry:
    tools: dict[str, Tool] = field(default_factory=dict)

    def add(self, name: str, description: str, input_model: type[BaseModel],
            run: Callable[[Any], Any]) -> None:
        self.tools[name] = Tool(name, description, input_model, run)

    def definitions(self) -> list[dict[str, Any]]:
        return [
            {"name": t.name, "description": t.description,
             "input_schema": t.input_model.model_json_schema()}
            for t in self.tools.values()
        ]

    def execute(self, call: ToolCall) -> ToolStep:
        """Never raises for a bad call: the model gets the error and can correct itself."""
        tool = self.tools.get(call.name)
        if tool is None:
            return ToolStep(call.name, call.input, f"Unknown tool {call.name}", True)
        try:
            result = tool.run(tool.input_model.model_validate(call.input))
        except ValidationError as exc:
            problems = "; ".join(f"{e['loc']}: {e['msg']}" for e in exc.errors())
            return ToolStep(call.name, call.input, f"Invalid input: {problems}", True)
        except ToolError as exc:
            return ToolStep(call.name, call.input, str(exc), True)
        output = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        return ToolStep(call.name, call.input, output, False)


@dataclass
class ToolLoopResult:
    text: str
    steps: list[ToolStep]
    completed: bool


def run_tool_loop(llm: LLMClient, *, task: str, system: str, user: str, registry: ToolRegistry,
                  max_turns: int = 6, tier: Tier = "balanced") -> ToolLoopResult:
    """Ask, run the requested tools, return the results, repeat until Claude answers."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": user}]
    steps: list[ToolStep] = []
    for _ in range(max_turns):
        response = llm.complete(task=task, system=system, messages=messages, tier=tier,
                                tools=registry.definitions())
        if not response.tool_calls:
            return ToolLoopResult(response.text, steps, True)
        # The whole content goes back unchanged, including any thinking blocks.
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for call in response.tool_calls:
            step = registry.execute(call)
            steps.append(step)
            results.append({"type": "tool_result", "tool_use_id": call.id,
                            "content": step.output, "is_error": step.is_error})
        messages.append({"role": "user", "content": results})
    return ToolLoopResult("Stopped: the turn limit was reached.", steps, False)
