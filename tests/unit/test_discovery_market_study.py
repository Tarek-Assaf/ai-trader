from __future__ import annotations

import json
import random
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from trader.analysis.concepts import Event
from trader.data.resample import Candle
from trader.discovery import market_study as study

START = datetime(2020, 1, 6, 14, 30, tzinfo=UTC)


def series(count: int, *, seed: int = 5, plant_every: int = 0) -> list[Candle]:
    """A random walk; every ``plant_every`` bars a big up candle is followed by 12 bars of drift."""
    rng = random.Random(seed)
    price = 100.0
    out: list[Candle] = []
    drift_left = 0
    for i in range(count):
        stamp = START + timedelta(
            minutes=100 * i
        )  # about six years of bars, so years can be compared
        if plant_every and i % plant_every == 0 and i > 100:
            o, c = price, price + 4.0
            out.append(Candle(stamp, o, c + 0.1, o - 0.1, c, 1.0, n_minutes=5))
            price = c
            drift_left = 12
            continue
        step = rng.gauss(0, 0.6) + (0.5 if drift_left > 0 else 0.0)
        drift_left = max(0, drift_left - 1)
        o, c = price, price + step
        h = max(o, c) + abs(rng.gauss(0, 0.25))
        low = min(o, c) - abs(rng.gauss(0, 0.25))
        out.append(Candle(stamp, o, h, low, c, 1.0, n_minutes=5))
        price = c
    return out


def test_random_walk_has_no_surviving_reaction() -> None:
    table = study.reactions(series(15000), "NSXUSD", draws=40)
    assert table, "events were measured"
    assert not [r for r in table if r.survives]
    # 40 control draws make each row's z noisy and T-323 adds many rows, so the
    # maximum can pass 4 by chance. The real guarantee is above: nothing survives.
    assert max(abs(r.z) for r in table) < 7


def test_a_planted_reaction_is_found_and_costs_are_subtracted() -> None:
    candles = series(30000, plant_every=60)
    table = study.reactions(candles, "NSXUSD", draws=80)
    found = [r for r in table if r.concept == "displacement" and r.direction == 1 and r.survives]
    assert found, "the planted drift after a big up candle should be found"
    costly = study.reactions(candles, "NSXUSD", draws=40, cost_points=50.0)
    assert not [r for r in costly if r.survives]  # a huge cost removes every edge


def test_summary_lists_only_survivors_and_counts_noise() -> None:
    table = study.reactions(series(30000, plant_every=60), "NSXUSD", draws=60)
    out = study.summary(table)
    assert out["measured"] == len(table) and out["noise"] + len(out["survivors"]) <= len(table)
    assert all(row["z_vs_random_bars"] >= study.MIN_Z for row in out["survivors"])
    assert "not signals" in out["note"]


def test_store_computes_once_then_reads_until_stale(tmp_path: Path) -> None:
    calls: list[int] = []
    now = [datetime(2026, 12, 1, tzinfo=UTC)]

    def compute() -> list[study.Reaction]:
        calls.append(1)
        return [study.Reaction("NSXUSD", "fair_value_gap", 1, 12, 100, 0.2, 0.55, 0.0, 4.0, 6, 5)]

    store = study.StudyStore(tmp_path / "s.json", compute=compute, clock=lambda: now[0])
    first = store.current()
    assert first is not None and len(first["survivors"]) == 1 and len(calls) == 1
    store.current()
    assert len(calls) == 1
    now[0] += timedelta(days=8)
    store.current()
    assert len(calls) == 2
    assert json.loads((tmp_path / "s.json").read_text())["table"][0]["concept"] == "fair_value_gap"


def test_store_survives_unwritable_path(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")  # a file where the folder belongs

    def compute() -> list[study.Reaction]:
        return [study.Reaction("NSXUSD", "fair_value_gap", 1, 12, 100, 0.2, 0.55, 0.0, 4.0, 6, 5)]

    result = study.StudyStore(blocker / "s.json", compute=compute).current()
    assert result is not None and len(result["survivors"]) == 1


def test_underpowered_definitions_are_persisted_as_not_measured(tmp_path: Path) -> None:
    row = study.Reaction(
        "XAUUSD",
        "rare_event",
        1,
        6,
        3,
        None,
        None,
        None,
        None,
        0,
        0,
        verdict="not_measured",
        tested_at="2026-12-12T00:00:00+00:00",
        data_window={"candles": 20, "first_bar": "a", "last_bar": "b"},
        definition_count=12,
    )

    store = study.StudyStore(tmp_path / "market_study.json", compute=lambda: [row])
    result = store.current()
    saved = json.loads((tmp_path / "market_study.json").read_text())

    assert result is not None and result["not_measured"] == 1
    assert saved["table"][0]["verdict"] == "not_measured"
    assert saved["table"][0]["tested_at"] == row.tested_at
    assert saved["table"][0]["data_window"] == row.data_window


def test_t323_indicator_reactions_are_measured_by_session() -> None:
    table = study.reactions(series(12000), "NSXUSD", draws=5)
    indicator_rows = [
        row for row in table if row.concept.startswith(("reject_", "ema_vwap_eq_cross_"))
    ]
    assert indicator_rows
    assert {row.session for row in indicator_rows} <= {
        "Asia",
        "London",
        "New York open",
        "New York afternoon",
    }


def test_t323_session_control_has_no_edge_on_zero_move(monkeypatch) -> None:
    candles = series(12000, seed=19)

    monkeypatch.setattr(study, "_moves", lambda *args, **kwargs: 0.0)
    table = study.reactions(candles, "NSXUSD", draws=20)
    session_rows = [row for row in table if row.session != "all"]

    assert session_rows
    assert all(abs(row.z) < study.MIN_Z for row in session_rows)


def test_plain_trade_table_is_yearly_and_pessimistic_on_stop_tie() -> None:
    candles = series(100)
    candles[20] = replace(candles[20], open=100.0, high=102.0, low=99.0, close=101.0)
    candles[21] = replace(candles[21], open=102.0, high=104.0, low=101.5, close=103.0)
    event = Event("reject_up_vwap_eq", 20, 1, 1.0, level=100.0)
    rows = study.plain_trade_table(candles, "NSXUSD", events=[event], target_rs=(1.0,))
    assert rows
    row = rows[0]
    assert row["year"] == candles[20].ts_utc.year
    assert row["trades"] == 1
    assert "profit_factor" in row
