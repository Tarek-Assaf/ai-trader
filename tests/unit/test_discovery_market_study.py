from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from trader.data.resample import Candle
from trader.discovery import market_study as study

START = datetime(2020, 1, 6, 14, 30, tzinfo=UTC)


def series(count: int, *, seed: int = 5, drift_after_gap: float = 0.0) -> list[Candle]:
    """A random walk; after every bullish fair-value gap it drifts up by ``drift_after_gap``."""
    rng = random.Random(seed)
    price = 100.0
    out: list[Candle] = []
    boost = 0
    for i in range(count):
        step = rng.gauss(0, 0.6) + (drift_after_gap if boost > 0 else 0.0)
        boost = max(0, boost - 1)
        o, c = price, price + step
        h = max(o, c) + abs(rng.gauss(0, 0.25))
        low = min(o, c) - abs(rng.gauss(0, 0.25))
        if drift_after_gap and len(out) >= 2 and low > out[-2].high:
            boost = 12
        out.append(Candle(START + timedelta(minutes=50 * i), o, h, low, c, 1.0, n_minutes=5))
        price = c
    return out


def test_random_walk_has_no_surviving_reaction() -> None:
    table = study.reactions(series(30000), "NSXUSD", draws=60)
    assert table, "events were measured"
    assert not [r for r in table if r.survives]
    assert max(abs(r.z) for r in table) < 4  # nothing stands far out of the control


def test_a_planted_reaction_is_found_and_costs_are_subtracted() -> None:
    candles = series(60000, drift_after_gap=0.35)
    table = study.reactions(candles, "NSXUSD", draws=80)
    found = [r for r in table if r.concept == "fair_value_gap" and r.direction == 1 and r.survives]
    assert found, "the planted drift after a bullish gap should be found"
    costly = study.reactions(candles, "NSXUSD", draws=40, cost_points=50.0)
    assert not [r for r in costly if r.survives]  # a huge cost removes every edge


def test_summary_lists_only_survivors_and_counts_noise() -> None:
    table = study.reactions(series(60000, drift_after_gap=0.35), "NSXUSD", draws=60)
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
