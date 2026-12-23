"""A small in-memory card system. In production this is your API gateway."""

import copy

from agentkit.cli import read_json


class CardSystem:
    def __init__(self, data: dict) -> None:
        self._customers = copy.deepcopy(data)

    @classmethod
    def from_file(cls, path):
        return cls(read_json(path))

    def card(self, customer_id: str, last4: str) -> dict | None:
        return self._customers[customer_id]["cards"].get(last4)

    def cards(self, customer_id: str) -> dict:
        return self._customers[customer_id]["cards"]
