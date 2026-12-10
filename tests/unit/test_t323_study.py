"""Unit coverage for the reproducible T-323 harness."""

from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from trader.analysis.concepts import Event
from trader.data.resample import Candle

ROOT = Path(__file__).resolve().parents[2]


def _module():
    path = ROOT / "scripts" / "research" / "t323_study.py"
    spec = importlib.util.spec_from_file_location("t323_study", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _candles(count: int = 80) -> tuple[Candle, ...]:
    start = datetime(2020, 1, 1, tzinfo=UTC)
    return tuple(
        Candle(
            ts_utc=start + timedelta(minutes=3 * index),
            open=100.0,
            high=101.0,
            low=99.0,
            close=100.0,
            volume=0.0,
        )
        for index in range(count)
    )


def test_year_split_parser_and_window_are_bounded() -> None:
    module = _module()
    assert module.parse_year_splits("2020-2023,2024-2025") == ((2020, 2023), (2024, 2025))
    window = module.split_window(_candles(), (2020, 2020), warmup_bars=10)
    assert len(window) == 80
    assert module.parse_numbers("4,6", cast=float) == (4.0, 6.0)


def test_multiple_testing_verdict_requires_adjusted_z() -> None:
    module = _module()
    row = {
        "events": 100,
        "mean_atr": 0.2,
        "z": 2.6,
        "years_measured": 5,
        "years_positive": 4,
    }
    assert module.reaction_verdict(row, 1) == "survives"
    assert module.reaction_verdict(row, 1000) == "tentative"


def test_four_year_selection_rule_allows_three_positive_years() -> None:
    module = _module()
    row = {
        "events": 100,
        "mean_atr": 0.2,
        "z": 2.6,
        "years_measured": 4,
        "years_positive": 3,
    }
    assert module.reaction_verdict(row, 1) == "survives"


def test_owner_stop_uses_stop_or_gap_open_and_arms_s2_next_bar() -> None:
    module = _module()
    candles = tuple(
        Candle(
            ts_utc=datetime(2021, 1, 1, tzinfo=UTC) + timedelta(minutes=3 * index),
            open=97.0 if index == 2 else 100.0,
            high=101.0,
            low=98.0 if index in (1, 2) else 99.5,
            close=100.0,
            volume=0.0,
        )
        for index in range(8)
    )
    event = Event("reject_up_ema9", 0, 1, 1.0, level=99.0)
    result = module._owner_exit_rows(
        candles, [event], instrument="NSXUSD", cost_points=0.0, years=(2021, 2021)
    )
    by_mode = {row["stop_mode"]: row for row in result["rows"]}
    # The entry bar's low is ignored for both modes; the next bar gaps below the stop.
    assert by_mode["S1"]["net"] == -3.0
    assert by_mode["S2"]["net"] == -3.0


def test_owner_counts_s1_gap_skip() -> None:
    module = _module()
    candles = _candles(20)
    event = Event("reject_up_ema9", 0, 1, 1.0, level=101.0)
    result = module._owner_exit_rows(
        candles, [event], instrument="NSXUSD", cost_points=0.0, years=(2020, 2020)
    )
    assert result["s1_gap_skipped"] == 1
    assert result["s1_gap_skipped_by_year"] == {"2020": 1}


def test_warmup_events_are_not_measured(monkeypatch) -> None:
    module = _module()
    candles = []
    for index in range(30):
        candles.append(
            Candle(
                ts_utc=datetime(2020, 12, 31, tzinfo=UTC) + timedelta(minutes=3 * index),
                open=100.0 + index * 0.01,
                high=101.0 + index * 0.01,
                low=99.0 + index * 0.01,
                close=100.2 + index * 0.01,
                volume=0.0,
            )
        )
    for index in range(30):
        candles.append(
            Candle(
                ts_utc=datetime(2021, 1, 1, tzinfo=UTC) + timedelta(minutes=3 * index),
                open=101.0 + index * 0.01,
                high=102.0 + index * 0.01,
                low=100.0 + index * 0.01,
                close=101.2 + index * 0.01,
                volume=0.0,
            )
        )
    events = [Event("reject_up_ema9", 20, 1, 1.0, level=100.0)] + [
        Event("reject_up_ema9", index, 1, 1.0, level=101.0)
        for index in range(35, 40)
    ]
    monkeypatch.setattr(module, "t323_events", lambda _: events)
    rows = module._study_reactions(
        tuple(candles), "NSXUSD", cost_points=0.0, years=(2021, 2021), min_events=1
    )
    assert rows
    assert all(set(row["year_metrics"]) == {"2021"} for row in rows)


def test_t323_events_have_no_future_index() -> None:
    module = _module()
    candles = _candles()
    events = module.t323_events(candles)
    assert all(0 <= event.index < len(candles) for event in events)
    prefix = module.t323_events(candles[:40])
    assert all(event.index < 40 for event in prefix)
