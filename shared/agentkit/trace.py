"""Records every model call so a run can be explained, costed and debugged."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field

from agentkit.config import PRICES

log = logging.getLogger("agentkit")


@dataclass(frozen=True)
class CallRecord:
    task: str
    model: str
    input_tokens: int
    output_tokens: int
    seconds: float


@dataclass
class Trace:
    calls: list[CallRecord] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(self, record: CallRecord) -> None:
        with self._lock:  # some workflows call the model from several threads
            self.calls.append(record)
        log.info(
            "llm_call task=%s model=%s in=%d out=%d seconds=%.2f",
            record.task, record.model, record.input_tokens, record.output_tokens, record.seconds,
        )

    @property
    def tasks(self) -> list[str]:
        return [c.task for c in self.calls]

    def cost_usd(self) -> float:
        total = 0.0
        for c in self.calls:
            price_in, price_out = PRICES.get(c.model, (0.0, 0.0))
            total += (c.input_tokens * price_in + c.output_tokens * price_out) / 1_000_000
        return total
