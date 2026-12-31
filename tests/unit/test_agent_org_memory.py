from datetime import datetime, timedelta, timezone

import pytest

from trader.agent_org.memory import AgentMemoryStore


NOW = datetime(2026, 12, 31, 6, tzinfo=timezone.utc)


def test_memory_is_namespaced_and_expires() -> None:
    store = AgentMemoryStore()
    store.put("chief", "latest", {"evidence_id": "e1"}, ttl=timedelta(minutes=5), now=NOW)
    assert store.get("chief", "latest", now=NOW) is not None
    assert store.get("auditor", "latest", now=NOW) is None
    assert store.get("chief", "latest", now=NOW + timedelta(minutes=5)) is None


def test_memory_is_bounded_per_agent() -> None:
    store = AgentMemoryStore(max_entries_per_agent=1)
    store.put("chief", "one", {}, ttl=timedelta(minutes=1), now=NOW)
    with pytest.raises(MemoryError):
        store.put("chief", "two", {}, ttl=timedelta(minutes=1), now=NOW)
    assert store.put("auditor", "one", {}, ttl=timedelta(minutes=1), now=NOW)


def test_memory_rejects_control_paths_and_naive_clock() -> None:
    store = AgentMemoryStore()
    with pytest.raises(ValueError):
        store.put("chief", "config/risk.yaml", {}, ttl=timedelta(minutes=1), now=NOW)
    with pytest.raises(ValueError):
        store.put("chief", "x", {}, ttl=timedelta(minutes=1), now=NOW.replace(tzinfo=None))
