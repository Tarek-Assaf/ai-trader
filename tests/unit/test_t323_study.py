"""Unit coverage for the reproducible T-323 harness."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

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


def test_default_costs_are_instrument_specific() -> None:
    module = _module()
    assert module.DEFAULT_COSTS_BY_INSTRUMENT["NSXUSD"] == (4.0, 6.0)
    assert module.DEFAULT_COSTS_BY_INSTRUMENT["XAUUSD"] == (1.6, 2.4)
    assert module.costs_for("NSXUSD", None) == (4.0, 6.0)
    assert module.costs_for("XAUUSD", None) == (1.6, 2.4)
    assert module.costs_for("UNKNOWN", (1.0, 2.0)) == (1.0, 2.0)
    with pytest.raises(ValueError, match="no default study costs"):
        module.costs_for("UNKNOWN", None)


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
    # S1 is live on the entry bar; S2 is not, so it fills where the next bar gaps open.
    assert by_mode["S1"]["net"] == -1.0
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


def test_exit_study_covers_rules_gap_precedence_and_day_cap(monkeypatch) -> None:
    module = _module()
    monkeypatch.setattr(module, "_exit_line", lambda *_: 99.5)
    start = datetime(2021, 1, 1, 12, 0, tzinfo=UTC)
    candles = []
    for index in range(30):
        candles.append(
            Candle(
                ts_utc=start + timedelta(minutes=3 * index),
                open=97.0 if index == 17 else 100.0,
                high=101.0,
                low=98.0 if index == 17 else 99.5,
                close=100.0,
                volume=0.0,
            )
        )
    event = Event("reject_up_ema9", 15, 1, 1.0, level=99.0)
    result = module._exit_study(
        tuple(candles),
        [event],
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2021, 2021),
        eligible_keys={("reject_up_ema9", 1, "London")},
        include_trade_records=True,
    )
    rules = {row["exit_rule"] for row in result["rows"]}
    assert rules == set(module.EXIT_RULES)
    # S1 sees the entry-bar gap and fills at the 97 open; S2 arms one bar later.
    s1 = next(row for row in result["rows"] if row["exit_rule"] == "S1")
    assert s1["net"] == -3.0
    time_18 = next(row for row in result["rows"] if row["exit_rule"] == "time_18")
    assert time_18["exit_time"] == 1
    assert time_18["avg_bars_held"] == 6
    assert any(row["exit_cap"] == 1 for row in result["rows"] if row["exit_rule"] == "time_108")
    assert result["excursions"]
    records = {(r["exit_rule"], r["exit_reason"]): r for r in result["trade_records"]}
    assert records[("S2", "stop")]["exit_index"] == 17
    assert records[("S2", "stop")]["exit_price"] == 97.0
    assert records[("flip", "cap")]["exit_index"] == 29
    assert records[("flip", "cap")]["exit_price"] == 100.0


def test_exit_study_day_cap_exits_at_last_close_of_the_utc_day(monkeypatch) -> None:
    module = _module()
    monkeypatch.setattr(module, "_exit_line", lambda *_: None)
    start = datetime(2021, 1, 4, 22, 33, tzinfo=UTC)
    candles = tuple(
        Candle(
            ts_utc=start + timedelta(minutes=3 * index),
            open=100.0,
            high=106.0,
            low=99.5,
            close=105.0 if index == 28 else 100.0,
            volume=0.0,
        )
        for index in range(40)
    )
    event = Event("reject_up_ema9", 20, 1, 1.0, level=99.0)
    result = module._exit_study(
        candles,
        [event],
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2021, 2021),
        eligible_keys={("reject_up_ema9", 1, module._session(candles[20].ts_utc))},
        include_trade_records=True,
    )
    records = {r["exit_rule"]: r for r in result["trade_records"]}
    assert records["time_108"]["exit_reason"] == "cap"
    assert records["time_108"]["exit_index"] == 28
    assert records["time_108"]["exit_price"] == 105.0


def test_exit_study_stop_precedes_flip_on_same_bar(monkeypatch) -> None:
    module = _module()
    monkeypatch.setattr(module, "_exit_line", lambda *_: 99.5)
    candles = tuple(
        Candle(
            ts_utc=datetime(2021, 1, 1, tzinfo=UTC) + timedelta(minutes=3 * index),
            open=100.0,
            high=101.0,
            low=99.0 if index == 21 else 99.5,
            close=99.0 if index == 21 else 100.0,
            volume=0.0,
        )
        for index in range(30)
    )
    event = Event("reject_up_ema9", 20, 1, 1.0, level=99.5)
    result = module._exit_study(
        candles,
        [event],
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2021, 2021),
        eligible_keys={("reject_up_ema9", 1, module._session(candles[20].ts_utc))},
        include_trade_records=True,
    )
    s1 = next(r for r in result["trade_records"] if r["exit_rule"] == "S1")
    assert s1["exit_reason"] == "stop"
    assert s1["exit_index"] == 21
    assert s1["exit_price"] == 99.5


def test_exit_study_s1_and_s2_flip_after_stop_check(monkeypatch) -> None:
    module = _module()
    monkeypatch.setattr(module, "_exit_line", lambda *_: 99.5)
    candles = tuple(
        Candle(
            ts_utc=datetime(2021, 1, 1, tzinfo=UTC) + timedelta(minutes=3 * index),
            open=100.0,
            high=100.5,
            low=99.5,
            close=99.0 if index == 21 else 100.0,
            volume=0.0,
        )
        for index in range(30)
    )
    event = Event("reject_up_ema9", 20, 1, 1.0, level=95.0)
    result = module._exit_study(
        candles,
        [event],
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2021, 2021),
        eligible_keys={("reject_up_ema9", 1, module._session(candles[20].ts_utc))},
    )
    by_rule = {row["exit_rule"]: row for row in result["rows"]}
    assert by_rule["S1"]["exit_flip"] == 1
    assert by_rule["S2"]["exit_flip"] == 1


def test_exit_study_rejects_invalid_stop_side_and_records_skip() -> None:
    module = _module()
    event = Event("reject_up_ema9", 15, 1, 1.0, level=101.0)
    result = module._exit_study(
        _candles(40),
        [event],
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2020, 2020),
        eligible_keys={("reject_up_ema9", 1, "Asia")},
    )
    assert result["rows"] == []
    assert result["s1_gap_skipped"] == 1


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
        Event("reject_up_ema9", index, 1, 1.0, level=101.0) for index in range(35, 40)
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


def _bars(stamps: list[datetime], closes: list[float]) -> tuple[Candle, ...]:
    return tuple(
        Candle(ts_utc=ts, open=100.0, high=max(101.0, c), low=min(99.5, c), close=c, volume=0.0)
        for ts, c in zip(stamps, closes, strict=True)
    )


def test_owner_flip_can_exit_on_the_entry_bar() -> None:
    module = _module()
    stamps = [datetime(2021, 1, 1, tzinfo=UTC) + timedelta(minutes=3 * i) for i in range(20)]
    closes = [100.0] * 20
    closes[11] = 99.6
    event = Event("reject_up_ema9", 10, 1, 1.0, level=99.0)
    result = module._owner_exit_rows(
        _bars(stamps, closes), [event], instrument="NSXUSD", cost_points=0.0, years=(2021, 2021)
    )
    for row in result["rows"]:
        assert row["exit_flip"] == 1
        assert row["avg_bars_held"] == 1.0


def test_planted_row_survives_selection_and_check_rows_exist(monkeypatch) -> None:
    module = _module()
    candles: list[Candle] = []
    marks: list[int] = []
    # Five Asia-session blocks a year, so one session group holds enough events.
    for year in range(2020, 2026):
        for day in range(1, 6):
            price = 100.0
            for index in range(160):
                if 20 <= index < 150 and index % 20 == 0:
                    marks.append(len(candles))
                if 20 <= index < 150 and 0 < index % 20 <= 6:
                    price += 1.0
                candles.append(
                    Candle(
                        ts_utc=datetime(year, 3, day, tzinfo=UTC) + timedelta(minutes=3 * index),
                        open=price,
                        high=price + 0.5,
                        low=price - 0.5,
                        close=price,
                        volume=0.0,
                    )
                )

    def planted_events(window: tuple[Candle, ...]) -> list[Event]:
        wanted = {candles[i].ts_utc for i in marks}
        return [
            Event("reject_up_ema9", i, 1, 1.0, level=c.low)
            for i, c in enumerate(window)
            if c.ts_utc in wanted
        ]

    monkeypatch.setattr(module, "t323_events", planted_events)
    train = module.study_window(
        candles, instrument="NSXUSD", timeframe=3, cost_points=0.0, years=(2020, 2023)
    )
    check = module.study_window(
        candles,
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2024, 2025),
        check_window=True,
    )
    six = next(row for row in train["reactions"] if row["horizon_bars"] == 6)
    assert six["verdict"] == "survives"
    assert six["minutes_after"] == 18
    assert any(set(row["year_metrics"]) == {"2024", "2025"} for row in check["reactions"])


def test_missing_holdout_is_refused(tmp_path: Path) -> None:
    module = _module()
    with pytest.raises(ValueError, match="holdout"):
        module._load_history(tmp_path, tmp_path / "absent", tmp_path, "NSXUSD", 3)


def test_run_writes_used_bar_range(tmp_path: Path, monkeypatch) -> None:
    module = _module()
    stamps = [
        datetime(year, 3, 1, tzinfo=UTC) + timedelta(minutes=3 * i)
        for year in (2018, 2020, 2024, 2026)
        for i in range(40)
    ]
    history = _bars(stamps, [100.0] * len(stamps))
    monkeypatch.setattr(module, "_load_history", lambda *_: history)
    args = argparse.Namespace(
        instruments="NSXUSD",
        timeframes="3",
        costs="4",
        years="2020-2023,2024-2025",
        out_dir=str(tmp_path),
        lake="unused",
        holdout="unused",
        config="unused",
        warmup_bars=10,
    )
    module.run(args)
    payload = json.loads((tmp_path / "NSXUSD_3m.json").read_text(encoding="utf-8"))
    assert payload["first_bar"].startswith("2020-03-01")
    assert payload["last_bar"].startswith("2024-03-01")
    assert payload["history_candles"] == 80


def test_study_window_records_every_tested_definition(monkeypatch) -> None:
    module = _module()
    candles = _candles(120)
    monkeypatch.setattr(
        module,
        "t323_events",
        lambda _: [
            Event("ema_cross_up_5_9", 30, 1, 1.0, level=100.0),
            Event("ema_cross_up_5_9", 40, 1, 1.0, level=100.0),
            Event("rsi_leave_30_up_14", 50, 1, 1.0, level=30.0),
        ],
    )
    result = module.study_window(
        candles,
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2020, 2020),
        warmup_bars=0,
    )
    assert result["tested_definitions"] == 6
    assert {row["concept"] for row in result["event_catalog"]} == {
        "ema_cross_up_5_9",
        "rsi_leave_30_up_14",
    }
    assert all(row["tested_at"] and row["data_window"] for row in result["event_catalog"])
    assert all(
        row["verdicts"] == ["not_measured"]
        for row in result["event_catalog"]
        if row["concept"] == "rsi_leave_30_up_14"
    )


def test_study_window_owner_exit_is_restricted_to_owner_events(monkeypatch) -> None:
    module = _module()
    candles = _candles(120)
    monkeypatch.setattr(
        module,
        "t323_events",
        lambda _: [
            Event("rsi_leave_30_up_14", 50, 1, 1.0, level=30.0),
            Event("reject_up_vwap_eq", 60, 1, 1.0, level=100.0),
        ],
    )
    result = module.study_window(
        candles,
        instrument="NSXUSD",
        timeframe=3,
        cost_points=0.0,
        years=(2020, 2020),
        warmup_bars=0,
    )
    assert result["owner_exit"]
    assert all(row["concept"].startswith("reject_") for row in result["owner_exit"])
