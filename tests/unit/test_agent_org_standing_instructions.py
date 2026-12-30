from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.interfaces import StandingInstruction
from trader.agent_org.standing_instructions import StandingInstructionCache


def instruction(
    *,
    start: datetime,
    end: datetime,
    account: str = "acct-01",
) -> StandingInstruction:
    return StandingInstruction(
        account=account,
        instrument="US100",
        session="ny_open",
        valid_from=start,
        valid_until=end,
        mode="allow",
        size_factor=1.0,
        stop_policy="as_signal",
        tp_policy="as_signal",
        manage_plan="default",
        set_by="trade_manager",
    )


def test_cache_returns_only_active_instruction():
    start = datetime(2026, 12, 30, 2, 0, tzinfo=UTC)
    end = start + timedelta(minutes=10)
    si = instruction(start=start, end=end)
    cache = StandingInstructionCache([si])

    assert cache.get("acct-01", "US100", "ny_open", now=start) == si
    assert cache.get("acct-01", "US100", "ny_open", now=end) is None
    assert cache.get("acct-02", "US100", "ny_open", now=start) is None


def test_cache_replaces_and_removes_by_full_key():
    start = datetime(2026, 12, 30, 2, 0, tzinfo=UTC)
    first = instruction(start=start, end=start + timedelta(minutes=10))
    second = instruction(start=start, end=start + timedelta(minutes=20)).model_copy(
        update={"mode": "block"}
    )
    cache = StandingInstructionCache([first])

    cache.put(second)
    assert len(cache) == 1
    assert cache.get("acct-01", "US100", "ny_open", now=start) == second
    assert cache.remove("acct-01", "US100", "ny_open") is True
    assert cache.remove("acct-01", "US100", "ny_open") is False
    assert len(cache) == 0


def test_cache_evicts_oldest_key_when_bounded():
    start = datetime(2026, 12, 30, 2, 0, tzinfo=UTC)
    first = instruction(start=start, end=start + timedelta(minutes=10))
    second = instruction(
        start=start,
        end=start + timedelta(minutes=10),
        account="acct-02",
    )
    cache = StandingInstructionCache([first], max_entries=1)

    cache.put(second)

    assert len(cache) == 1
    assert cache.get("acct-01", "US100", "ny_open", now=start) is None
    assert cache.get("acct-02", "US100", "ny_open", now=start) == second


def test_cache_rejects_invalid_max_entries():
    with pytest.raises(ValueError, match="max_entries"):
        StandingInstructionCache(max_entries=0)


def test_cache_rejects_naive_or_reversed_windows():
    naive = datetime(2026, 12, 30, 2, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        StandingInstructionCache([instruction(start=naive, end=naive + timedelta(minutes=1))])

    start = datetime(2026, 12, 30, 2, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="valid_until"):
        StandingInstructionCache([instruction(start=start, end=start)])
