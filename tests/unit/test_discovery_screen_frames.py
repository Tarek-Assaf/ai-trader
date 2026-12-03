"""Screening builds only the two frames it scores, and later studies stay unchanged."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import pytest

from trader.data.resample import Candle
from trader.discovery.study import BacktestBench
from trader.lab.engine import IndicatorCache
from trader.lab.spec import parse_strategy_spec


def _candles(count: int = 3000) -> tuple[Candle, ...]:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    out: list[Candle] = []
    price = 100.0
    for index in range(count):
        close = 100.0 + 5.0 * math.sin(index / 40.0)
        out.append(
            Candle(
                ts_utc=start + timedelta(minutes=index),
                open=price,
                high=max(price, close) + 0.5,
                low=min(price, close) - 0.5,
                close=close,
                series_key=("NSXUSD",),
            )
        )
        price = close
    return tuple(out)


def test_screen_loads_once_and_builds_only_its_two_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = parse_strategy_spec(
        {
            "schema_version": 1,
            "instrument": "NSXUSD",
            "direction": "long",
            "timeframe_minutes": 1,
            "entry_conditions": [
                {"indicator": "rsi", "period": 14, "operator": "lt", "threshold": 35}
            ],
            "exit_rules": [{"kind": "stop", "distance": 1.0}, {"kind": "target", "distance": 1.0}],
        }
    )
    loads: list[tuple[str, int]] = []
    built: list[int] = []
    original = IndicatorCache.from_candles.__func__  # type: ignore[attr-defined]

    def counting(cls: type[IndicatorCache], candles: object, timeframe: int) -> IndicatorCache:
        cache = original(cls, candles, timeframe)
        built.append(len(cache.bars))
        return cache

    def loader(instrument: str, timeframe: int) -> tuple[Candle, ...]:
        loads.append((instrument, timeframe))
        return _candles()

    monkeypatch.setattr(IndicatorCache, "from_candles", classmethod(counting))
    bench = BacktestBench(candle_loader=loader)

    first = bench.screen(spec)
    assert len(built) == 2
    assert first["fit"]["trades"] > 0
    assert bench.screen(spec) == first
    assert len(built) == 2

    # A study afterwards builds the whole in-sample frame once, from the same loaded candles.
    bench._frame("NSXUSD", 1)
    assert len(built) == 3
    assert built[2] == built[0] + built[1]
    assert loads == [("NSXUSD", 1)]
