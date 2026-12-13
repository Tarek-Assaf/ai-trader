import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.research.t326_market_drivers import planted_effect_test, study

from trader.data.resample import Candle


def _candles(count: int = 180) -> tuple[Candle, ...]:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    return tuple(
        Candle(
            start + timedelta(minutes=5 * i),
            100 + i * 0.01,
            100.2 + i * 0.01,
            99.8 + i * 0.01,
            100 + i * 0.01 + (0.05 if i % 9 == 0 else 0),
        )
        for i in range(count)
    )


def _multi_year_candles() -> tuple[Candle, ...]:
    candles = []
    for year in range(2020, 2025):
        for day in range(4):
            start = datetime(year, 1, 1, tzinfo=UTC) + timedelta(days=day)
            for i in range(80):
                close = 100 + year - 2020 + day * 0.2 + i * 0.01
                candles.append(
                    Candle(
                        start + timedelta(minutes=3 * i),
                        close - 0.05,
                        close + 0.1,
                        close - 0.1,
                        close + (0.02 if i % 7 == 0 else 0),
                    )
                )
    return tuple(candles)


def test_planted_effect_is_detected() -> None:
    assert planted_effect_test()["passed"]


def test_study_marks_causal_and_keeps_report_shape() -> None:
    result = study(_candles(), "NSXUSD", 4.0, 5)
    assert result["no_lookahead"] is True
    assert result["walk_forward"]["no_lookahead"] is True
    assert result["planted_effect_test"]["passed"] is True


def test_three_minute_study_has_walk_forward_windows_for_each_horizon() -> None:
    result = study(_multi_year_candles(), "NSXUSD", 4.0, 3)
    horizons = result["walk_forward"]["horizons"]
    assert set(horizons) == {"10", "20", "60"}
    assert all(horizons[key]["windows"] for key in horizons)
    assert result["no_lookahead_test"]["rows"]
