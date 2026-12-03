"""Reusing the frame an indicator cache already built must not change any backtest result."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import pytest

from trader.data.resample import Candle
from trader.lab import backtest, engine
from trader.lab.backtest import run_backtest
from trader.lab.engine import IndicatorCache
from trader.lab.spec import parse_strategy_spec


def _candles(count: int = 3000) -> tuple[Candle, ...]:
    out = []
    price = 100.0
    start = datetime(2024, 1, 2, tzinfo=UTC)
    for index in range(count):
        close = 100.0 + 5.0 * math.sin(index / 37.0) + math.sin(index / 5.0)
        out.append(
            Candle(
                start + timedelta(minutes=index),
                price,
                max(price, close) + 0.3,
                min(price, close) - 0.3,
                close,
                1.0,
            )
        )
        price = close
    return tuple(out)


def _spec(timeframe: int):
    return parse_strategy_spec(
        {
            "schema_version": 1,
            "instrument": "NSXUSD",
            "direction": "long",
            "timeframe_minutes": timeframe,
            "entry_conditions": [
                {"indicator": "rsi", "period": 14, "operator": "lt", "threshold": 35}
            ],
            "exit_rules": [
                {"kind": "stop", "distance": 1.5, "unit": "atr"},
                {"kind": "target", "distance": 2.0, "unit": "atr"},
            ],
        }
    )


@pytest.mark.parametrize("timeframe", [1, 5])
def test_reusing_the_cached_frame_gives_the_same_result_without_resampling(
    timeframe: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _spec(timeframe)
    candles = _candles()
    expected = run_backtest(spec, candles)
    cache = IndicatorCache.from_candles(candles, timeframe)

    def forbidden(*_args: object) -> None:
        raise AssertionError("the cached frame was resampled again")

    monkeypatch.setattr(backtest, "resample_ohlc", forbidden)
    monkeypatch.setattr(engine, "resample_ohlc", forbidden)

    assert expected.trades
    assert run_backtest(spec, candles, indicator_cache=cache) == expected
    assert run_backtest(spec, cache.bars, indicator_cache=cache) == expected


def test_a_cached_frame_of_another_timeframe_is_not_reused() -> None:
    candles = _candles()
    cache = IndicatorCache.from_candles(candles, 1)

    for frame in (candles, cache.bars):
        with pytest.raises(ValueError, match="does not match"):
            run_backtest(_spec(5), frame, indicator_cache=cache)
