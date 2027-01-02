from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from trader.reports.forward_bar_retention import ForwardBar, ForwardBarRetention


def bar(second: int) -> ForwardBar:
    return ForwardBar(
        closed_at=datetime(2027, 1, 2, 6, 0, 0, tzinfo=UTC) + timedelta(seconds=second),
        open=Decimal("1"),
        high=Decimal("2"),
        low=Decimal("0"),
        close=Decimal("1.5"),
    )


def test_blocked_window_retains_only_forward_bars_and_flags_gaps():
    store = ForwardBarRetention()
    store.start(
        alert_id="a1",
        account_id="acct-02",
        instrument="GOLD",
        signal_at=datetime(2027, 1, 2, 6, 0, 0, tzinfo=UTC),
        state="blocked",
    )
    assert store.append("a1", bar(1))
    assert store.append("a1", bar(60))
    assert store.finalize("a1", datetime(2027, 1, 2, 6, 1, tzinfo=UTC))["missing_data"] is False


def test_empty_window_is_explicitly_missing_not_invented():
    store = ForwardBarRetention()
    store.start(
        alert_id="a2",
        account_id="acct-01",
        instrument="US100",
        signal_at=datetime(2027, 1, 2, 6, 0, tzinfo=UTC),
        state="executed",
    )
    result = store.finalize("a2", datetime(2027, 1, 2, 6, 1, tzinfo=UTC))
    assert result["missing_data"] is True
    assert result["missing_reason"] == "no_forward_bars_observed"
    assert result["bars"] == []


def test_rejects_backfill_out_of_order_duplicate_and_outside_horizon():
    store = ForwardBarRetention()
    store.start(
        alert_id="a3",
        account_id="acct-01",
        instrument="US100",
        signal_at=datetime(2027, 1, 2, 6, 0, tzinfo=UTC),
        state="executed",
    )
    with pytest.raises(ValueError, match="only forward"):
        store.append("a3", bar(1), source="backfill")
    assert store.append("a3", bar(10))
    assert not store.append("a3", bar(10))
    with pytest.raises(ValueError, match="timestamp order"):
        store.append("a3", bar(5))
    with pytest.raises(ValueError, match="outside"):
        store.append("a3", bar(61))


def test_invalid_state_and_signal_bar_are_rejected():
    store = ForwardBarRetention()
    with pytest.raises(ValueError, match="state"):
        store.start(
            alert_id="a4",
            account_id="acct-01",
            instrument="US100",
            signal_at=datetime(2027, 1, 2, 6, 0, tzinfo=UTC),
            state="unknown",
        )
    store.start(
        alert_id="a5",
        account_id="acct-01",
        instrument="US100",
        signal_at=datetime(2027, 1, 2, 6, tzinfo=UTC),
        state="executed",
    )
    with pytest.raises(ValueError, match="after"):
        store.append("a5", bar(0))
