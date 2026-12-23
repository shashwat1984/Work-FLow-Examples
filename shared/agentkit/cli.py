"""The same command-line behaviour for every example."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agentkit.errors import LLMError
from agentkit.llm import Handler, LLMClient, create_client


def heading(text: str) -> None:
    print(f"\n--- {text} ---")


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_example(title: str, handlers: dict[str, Handler],
                body: Callable[[LLMClient, argparse.Namespace], None],
                add_arguments: Callable[[argparse.ArgumentParser], None] | None = None) -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--mode", choices=["auto", "live", "offline"],
                        help="override LLM_MODE for this run")
    if add_arguments:
        add_arguments(parser)
    args = parser.parse_args()
    try:
        llm = create_client(handlers, args.mode)
    except ValueError as exc:
        parser.error(str(exc))
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "WARNING"),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    print(f"{title}  [{llm.settings.mode} mode]")
    try:
        body(llm, args)
    except LLMError as exc:
        print(f"\nStopped: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    footer = f"\nModel calls: {len(llm.trace.calls)}"
    if llm.settings.mode == "live":
        footer += f" | estimated cost: ${llm.trace.cost_usd():.4f}"
    print(footer)
