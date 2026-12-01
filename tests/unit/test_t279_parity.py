"""The parity replay must compare an alert with the bar that had just closed."""

from __future__ import annotations

import random
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from scripts.t279_native_vs_alert_parity import (
    Alert,
    BarState,
    distinct_alerts,
    first_failing_gate,
    match_alerts,
    parse_alert_rows,
    replay,
)

from trader.experiments.tai_demo import ClosedBar
from trader.experiments.tai_wiring import TaiSignalProvider

START = datetime(2026, 11, 3, 18, 0, tzinfo=UTC)


def _alert(at: datetime, direction: str = "BUY", account: str = "01") -> Alert:
    return Alert(account, at, "GOLD", direction, None, None)


def _native(at: datetime, direction: str = "BUY") -> dict[str, object]:
    return {"at": at.isoformat(), "epic": "GOLD", "direction": direction}


def _row(at: datetime, event: str, account: str = "01") -> dict[str, Any]:
    return {
        "created_at": at.isoformat(),
        "event_type": event,
        "account": account,
        "payload": {"epic": "GOLD", "direction": "SELL"},
    }


def test_order_legs_and_second_accounts_are_not_extra_alerts() -> None:
    received = datetime(2026, 11, 11, 9, 42, 4, tzinfo=UTC)
    rows = [
        _row(received, "external_signal"),
        *(_row(received + timedelta(seconds=5), "entry") for _ in range(3)),
        _row(received + timedelta(seconds=1), "external_signal", "02"),
        _row(received + timedelta(minutes=3), "duplicate_external_signal"),
    ]
    recorded = parse_alert_rows(rows, START, None)
    assert len(recorded) == 3
    alerts = distinct_alerts(recorded)
    assert [item.account for item in alerts] == ["01,02", "01"]


def test_the_signal_bar_is_the_one_that_had_just_closed() -> None:
    assert _alert(START.replace(minute=9, second=2)).signal_bar == START.replace(minute=6)
    assert _alert(START.replace(minute=11, second=59)).signal_bar == START.replace(minute=6)


def test_matching_uses_the_signal_bar_and_one_bar_either_side() -> None:
    alert = _alert(START.replace(minute=9, second=2))
    for minute, expected in ((0, False), (3, True), (6, True), (9, True), (12, False)):
        pairs, _used = match_alerts([alert], [_native(START.replace(minute=minute))])
        assert bool(pairs) is expected, minute
    assert not match_alerts([alert], [_native(START.replace(minute=6), "SELL")])[0]


def test_an_exact_bar_match_is_not_taken_by_a_neighbouring_alert() -> None:
    early = _alert(START.replace(minute=6, second=2))  # signal bar 18:03
    exact = _alert(START.replace(minute=9, second=2))  # signal bar 18:06
    pairs, _used = match_alerts([early, exact], [_native(START.replace(minute=6))])
    assert pairs == {1: 0}


def _bar(index: int, close: float) -> ClosedBar:
    return ClosedBar(
        at=START + timedelta(minutes=3 * index),
        epic="GOLD",
        open=Decimal(str(close)),
        high=Decimal(str(close + 1)),
        low=Decimal(str(close - 1)),
        close=Decimal(str(close)),
        timeframe_minutes=3,
        closed=True,
        market_open=True,
        in_break=False,
        volume=Decimal("0"),
    )


def _features(count: int, **last: Any) -> Mapping[str, list[Any]]:
    values: dict[str, Any] = {
        "ema": 110.0,
        "adx": 10.0,
        "plus_di": 10.0,
        "minus_di": 30.0,
        "atr": 2.0,
        "vwap": 101.0,
        "buy": False,
        "sell": False,
    }
    values.update(last)
    return {name: [value] * count for name, value in values.items()}


def test_the_failing_gate_is_the_one_for_the_alerts_own_direction() -> None:
    bars = tuple(_bar(index, 100.0) for index in range(10))
    ready = BarState(None, refresh_ready=True)
    # Below the EMA: a BUY fails there, a SELL passes it and fails on ADX.
    assert first_failing_gate(bars, 9, "SELL", _features(10), ready, 5) == "adx"
    assert first_failing_gate(bars, 9, "BUY", _features(10), ready, 5) == "ema200"
    idle = BarState(None, refresh_ready=False)
    assert first_failing_gate(bars, 9, "SELL", _features(10), idle, 5) == "ha_cross"
    passing = _features(10, adx=30.0, sell=True)
    assert first_failing_gate(bars, 9, "SELL", passing, BarState("BUY", False), 5) == (
        "chain_in_trade"
    )
    assert first_failing_gate(bars, 3, "SELL", passing, idle, 5) == "warmup"


@pytest.mark.parametrize("mode", ["closed", "forming"])
def test_replay_gives_the_signals_the_runtime_port_gives(mode: str) -> None:
    rng = random.Random(1)
    price, drift = 2000.0, 0.1
    bars = []
    for index in range(1500):
        if index % 240 == 0:
            drift = rng.choice([-0.1, 0.1])
        price += drift + rng.gauss(0, 0.8)
        bars.append(_bar(index, round(price, 3)))
    provider = TaiSignalProvider(minimum_history=300, ha_mode=mode)
    expected = []
    for bar in bars:
        signal = provider(bar)
        if signal is not None:
            expected.append((bar.at.isoformat(), signal.direction.value))
    assert expected, "the fixture must produce signals"
    alerts = [
        _alert(datetime.fromisoformat(at) + timedelta(minutes=3, seconds=2), direction)
        for at, direction in expected
    ]
    result: Any = replay(bars, alerts, mode, bars[0].at, None)
    assert [(item["at"], item["direction"]) for item in result["native_signals"]] == expected
    market = result["by_epic"]["GOLD"]
    assert market["matched"] == market["matched_on_signal_bar"] == len(expected)
    assert market["unmatched"] == [] and market["native_signals_without_alert"] == []


def test_a_missing_signal_bar_is_reported_and_no_later_bar_is_borrowed() -> None:
    bars = tuple(_bar(index, 100.0) for index in range(20) if index != 10)
    alert = _alert(START + timedelta(minutes=33, seconds=2))
    result: Any = replay(bars, [alert], "closed", START, None, minimum_history=300)
    (row,) = result["by_epic"]["GOLD"]["unmatched"]
    assert row["first_failing_gate"] == "no_replay_bar" and row["gate_inputs"] == {}
