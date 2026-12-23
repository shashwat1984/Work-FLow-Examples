"""Diagnose two faults that need different paths."""

from pathlib import Path

from react_agent.network import NetworkTools
from react_agent.offline import HANDLERS
from react_agent.workflow import FaultDiagnoser

from agentkit.cli import heading, read_json, run_example


def body(llm, args):
    data = read_json(Path(__file__).parent / "data/network.json")
    for ticket in data["tickets"]:
        heading(ticket)
        result = FaultDiagnoser(llm, NetworkTools(data)).run(ticket)
        for number, step in enumerate(result.steps, start=1):
            print(f"{number}. Reason: {step.rationale}")
            print(f"   Act: {step.action}({step.target})")
            print(f"   Observe: {step.observation}")
        print(f"Root cause: {result.root_cause or 'not found, ' + result.stop_reason}")


if __name__ == "__main__":
    run_example("ReAct: network fault diagnosis", HANDLERS, body)
