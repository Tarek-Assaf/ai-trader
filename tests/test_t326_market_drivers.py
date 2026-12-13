import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from scripts.research import t326_market_drivers as module
from scripts.research.t326_market_drivers import (
    FEATURES,
    _walk_forward_lines,
    planted_effect_test,
    study,
)

from trader.data.resample import Candle, resample_ohlc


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
    assert result["no_lookahead_test"]["passed"] is True
    for row in result["event_study"]:
        low, high = row["control_move_range_atr"]
        assert low <= row["control_mean_move_atr"] <= high
    for horizon in horizons.values():
        assert 0.0 <= horizon["up_rate"] <= 1.0
    lines = _walk_forward_lines(result["walk_forward"])
    assert any("out-of-sample share explained" in line for line in lines)


def test_control_range_is_over_repeat_means(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "CONTROL_REPEATS", 1)
    result = study(_multi_year_candles(), "NSXUSD", 4.0, 3)
    for row in result["event_study"]:
        low, high = row["control_move_range_atr"]
        assert low == high == row["control_mean_move_atr"]


def test_event_study_is_ranked_across_horizons() -> None:
    result = study(_multi_year_candles(), "NSXUSD", 4.0, 3)
    effects = [abs(row["effect_vs_control"]) for row in result["event_study"]]
    assert effects == sorted(effects, reverse=True)


def test_year_by_year_resampling_matches_the_whole_series() -> None:
    stamps = [
        start + timedelta(minutes=i)
        for start in (datetime(2020, 12, 31, 23, 0, tzinfo=UTC), datetime(2022, 1, 1, tzinfo=UTC))
        for i in range(120)
    ]
    prices = [100.0 + i % 7 for i in range(len(stamps))]
    series = SimpleNamespace(
        ts_utc=stamps,
        open=prices,
        high=[p + 1 for p in prices],
        low=[p - 1 for p in prices],
        close=prices,
    )
    whole = resample_ohlc(
        [Candle(t, p, p + 1, p - 1, p) for t, p in zip(stamps, prices, strict=True)], 3
    )
    assert module._select_years(series, 3, None) == tuple(x for x in whole if x.complete)
    assert {x.ts_utc.year for x in module._select_years(series, 3, 1)} == {2020}


def test_no_lookahead_check_catches_a_leak(monkeypatch: pytest.MonkeyPatch) -> None:
    def leaking(candles: tuple[Candle, ...]) -> list[dict[str, float]]:
        return [{name: candles[-1].close for name in FEATURES} for _ in candles]

    monkeypatch.setattr(module, "_features", leaking)
    assert module.no_lookahead_test(_candles())["passed"] is False


def test_years_held_lists_only_years_the_variable_helped() -> None:
    result = study(_multi_year_candles(), "NSXUSD", 4.0, 3)
    for horizon in result["walk_forward"]["horizons"].values():
        for row in horizon["ranking"]:
            helped = [
                window["test_year"]
                for window in horizon["windows"]
                if window["permutation_importance"][row["feature"]] > 0
            ]
            # Window values are rounded, so a tiny positive drop may show as zero.
            assert set(helped) <= set(row["years_held"])
