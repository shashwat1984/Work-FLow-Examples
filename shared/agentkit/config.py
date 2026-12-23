"""Configuration comes from environment variables (or a .env file at the repo root)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# USD per million tokens (input, output), from the Claude pricing page, December 2026.
# Used only for the cost estimate printed after a live run.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # prompts up to 100,000 tokens
    "claude-sonnet-5-6": (2.0, 10.0),
    "claude-opus-5-6": (4.0, 20.0),
}


def load_dotenv(path: Path) -> None:
    """Read KEY=VALUE lines. Real environment variables always win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if sep and key and not key.startswith("#"):
            os.environ.setdefault(key, value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    mode: str = "offline"
    api_key: str | None = field(default=None, repr=False)  # repr=False keeps the key out of logs
    models: dict[str, str] = field(
        default_factory=lambda: {
            "fast": "claude-haiku-5-5",
            "balanced": "claude-sonnet-5-6",
            "deep": "claude-opus-5-6",
        }
    )
    max_tokens: int = 8000
    timeout_seconds: float = 120.0

    @classmethod
    def from_env(cls, mode: str | None = None) -> Settings:
        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
        key = os.getenv("ANTHROPIC_API_KEY") or None
        mode = mode or os.getenv("LLM_MODE", "auto")
        if mode not in {"auto", "live", "offline"}:
            raise ValueError(f"LLM_MODE must be auto, live or offline, not {mode!r}")
        if mode == "auto":
            mode = "live" if key else "offline"
        if mode == "live" and not key:
            raise ValueError("Live mode needs ANTHROPIC_API_KEY (see .env.example)")
        defaults = cls()
        return cls(
            mode=mode,
            api_key=key,
            models={
                tier: os.getenv(f"MODEL_{tier.upper()}", name)
                for tier, name in defaults.models.items()
            },
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", defaults.max_tokens)),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", defaults.timeout_seconds)),
        )
