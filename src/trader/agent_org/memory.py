"""Small, bounded memory store for agent state.

The store is deliberately in-process and namespaced.  It is for ephemeral
agent context and evidence references, not broker state or trading controls.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


@dataclass(frozen=True)
class MemoryRecord:
    agent: str
    key: str
    value: Mapping[str, Any]
    expires_at: datetime


class AgentMemoryStore:
    """Bounded namespaced memory with explicit TTL and deterministic expiry."""

    def __init__(self, *, max_entries_per_agent: int = 256) -> None:
        if max_entries_per_agent < 1:
            raise ValueError("max_entries_per_agent must be positive")
        self.max_entries_per_agent = max_entries_per_agent
        self._items: dict[tuple[str, str], MemoryRecord] = {}

    @staticmethod
    def _validate(agent: str, key: str, ttl: timedelta) -> None:
        if not agent or any(char in agent for char in ":/ "):
            raise ValueError("invalid agent namespace")
        if not key or len(key) > 200 or key.startswith("config/"):
            raise ValueError("invalid memory key")
        if ttl <= timedelta(0):
            raise ValueError("ttl must be positive")

    def put(
        self,
        agent: str,
        key: str,
        value: Mapping[str, Any],
        *,
        ttl: timedelta,
        now: datetime | None = None,
    ) -> MemoryRecord:
        self._validate(agent, key, ttl)
        if not isinstance(value, Mapping):
            raise TypeError("memory values must be mappings")
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        self._purge(current)
        existing = (agent, key) in self._items
        agent_count = sum(record.agent == agent for record in self._items.values())
        if not existing and agent_count >= self.max_entries_per_agent:
            raise MemoryError(f"memory limit reached for {agent}")
        record = MemoryRecord(agent, key, dict(value), current + ttl)
        self._items[(agent, key)] = record
        return record

    def get(self, agent: str, key: str, *, now: datetime | None = None) -> MemoryRecord | None:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        self._purge(current)
        return self._items.get((agent, key))

    def delete(self, agent: str, key: str) -> bool:
        return self._items.pop((agent, key), None) is not None

    def clear_agent(self, agent: str) -> int:
        keys = [key for key in self._items if key[0] == agent]
        for key in keys:
            del self._items[key]
        return len(keys)

    def _purge(self, now: datetime) -> None:
        expired = [key for key, record in self._items.items() if record.expires_at <= now]
        for key in expired:
            del self._items[key]
