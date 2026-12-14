"""Agent memory control: per-user, TTL-bound, PII-redacted, inspectable and erasable (right to erasure)."""
from __future__ import annotations

import time
from collections import defaultdict

from aicommon import Guardrails


class GovernedMemory:
    def __init__(self, ttl_seconds: int = 7 * 24 * 3600, max_items: int = 50):
        self.ttl, self.max = ttl_seconds, max_items
        self._items: dict[str, list[tuple[float, str]]] = defaultdict(list)

    def add(self, user: str, text: str):
        clean = Guardrails.redact(text)[0]
        self._items[user] = (self._items[user] + [(time.time(), clean)])[-self.max:]

    def recall(self, user: str, n: int = 6) -> list[str]:
        cutoff = time.time() - self.ttl
        self._items[user] = [(t, s) for t, s in self._items[user] if t >= cutoff]
        return [s for _, s in self._items[user][-n:]]

    def export(self, user: str) -> list[str]:
        return self.recall(user, n=self.max)

    def erase(self, user: str) -> int:
        return len(self._items.pop(user, []))
