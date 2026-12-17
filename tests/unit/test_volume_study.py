from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from trader.discovery import volume_study as vs


def _minutes(start: datetime, count: int, price: float = 100.0, volume: float = 10.0):
    prices, volumes = {}, {}
    for i in range(count):
        stamp = start + timedelta(minutes=i)
        prices[stamp] = (price, price + 0.1, price - 0.1, price)
        volumes[stamp] = volume
    return prices, volumes


def test_session_label_uses_new_york_hours_across_dst() -> None:
    assert vs.session_label(datetime(2024, 1, 10, 14, 30, tzinfo=UTC)) == "open"  # 09:30 EST
    assert vs.session_label(datetime(2024, 7, 10, 14, 30, tzinfo=UTC)) == "mid"  # 10:30 EDT
    assert vs.session_label(datetime(2024, 7, 10, 13, 30, tzinfo=UTC)) == "open"  # 09:30 EDT
    assert vs.session_label(datetime(2024, 7, 10, 19, 45, tzinfo=UTC)) == "close"
    assert vs.session_label(datetime(2024, 7, 10, 22, 0, tzinfo=UTC)) is None


def test_build_bars_drops_incomplete_bins_and_missing_volume() -> None:
    start = datetime(2024, 7, 10, 13, 30, tzinfo=UTC)
    prices, volumes = _minutes(start, 7)
    del volumes[start + timedelta(minutes=4)]  # second 3m bin loses a minute of volume
    bars = vs.build_bars(prices, volumes, 3)
    assert [b.start for b in bars] == [
        start,
        start + timedelta(minutes=3),
    ]  # 7th minute alone dropped
    assert bars[0].volume == 30.0 and bars[1].volume is None


def test_relative_volume_uses_only_earlier_sessions() -> None:
    features = vs.Features()
    day = datetime(2024, 7, 1, 13, 30, tzinfo=UTC)
    seen: list[Any] = []
    for session in range(8):
        stamp = day + timedelta(days=session)
        volume = 100.0 if session < 7 else 500.0
        bar = vs.Bar(stamp, 100, 101, 99, 100.5, volume)
        seen.append(features.update(bar))
    # the spike on day 8 is compared with the 7 earlier days only (median 100), so it is an event
    assert any(name == "spike_follow" for name, _ in seen[-1])
    assert all(
        not events for events in seen[:5]
    )  # fewer than 5 earlier sessions: no relative volume


def test_vwap_cross_is_labelled_by_relative_volume() -> None:
    features = vs.Features()
    day = datetime(2024, 7, 1, 13, 30, tzinfo=UTC)
    for session in range(6):  # six earlier days give every time-of-day bucket a volume history
        for step, price in enumerate((100.0, 102.0, 102.0)):
            stamp = day + timedelta(days=session, minutes=3 * step)
            features.update(vs.Bar(stamp, price, price + 0.2, price - 0.2, price, 100.0))
    last = day + timedelta(days=7)
    features.update(vs.Bar(last, 100, 100.2, 99.8, 100, 100.0))
    features.update(vs.Bar(last + timedelta(minutes=3), 102, 102.2, 101.8, 102, 100.0))
    events = features.update(vs.Bar(last + timedelta(minutes=6), 102, 102.2, 97.8, 98, 300.0))
    assert ("vwap_cross_volume", -1) in events


def test_streaming_matches_a_hand_computed_move_and_control() -> None:
    tally = vs.Tally()
    start = datetime(2024, 7, 1, 13, 30, tzinfo=UTC)
    bars = []
    for i in range(60):
        close = 100.0 + i
        bars.append(
            vs.Bar(start + timedelta(minutes=3 * i), close, close + 1, close - 1, close, 10.0)
        )
    count = vs.stream_bars(bars, 3, 0.0, tally)
    assert count == 60
    key = (6, 2024, "open", 1)
    assert tally.control[key][0] > 0 and tally.control[key][1] > 0  # a steady rise pays longs
    key_short = (6, 2024, "open", -1)
    assert tally.control[key_short][1] < 0


def test_evaluate_requires_selection_and_holdout_to_agree() -> None:
    rng = random.Random(7)
    tally = vs.Tally()
    for year in (2020, 2021, 2022, 2023, 2024, 2025):
        for _ in range(60):
            tally.add_control(6, year, "open", 1, rng.gauss(0, 1))
        for _ in range(50):
            tally.add_event("good", 1, 6, year, 0.8 + rng.gauss(0, 0.2))
            tally.add_event(
                "holdout_fails", 1, 6, year, (0.8 if year < 2024 else -0.8) + rng.gauss(0, 0.2)
            )
    rows = {r["definition"]: r for r in vs.evaluate(tally, 3, 2)}
    assert rows["good"]["survives"] is True
    assert rows["holdout_fails"]["survives"] is False


def test_run_on_random_walk_finds_no_survivors(tmp_path: Path) -> None:
    rng = random.Random(3)

    def reader(*_roots: Path):
        price = 100.0
        for year in range(2020, 2026):
            prices, volumes = {}, {}
            for day in range(1, 21):
                if datetime(year, 3, day, tzinfo=UTC).weekday() >= 5:
                    continue
                for minute in range(13 * 60 + 30, 20 * 60):
                    stamp = datetime(year, 3, day, minute // 60, minute % 60, tzinfo=UTC)
                    step = rng.gauss(0, 0.05)
                    prices[stamp] = (price, price + abs(step), price - abs(step), price + step)
                    price += step
                    volumes[stamp] = 100 * (1 + rng.random())
            yield prices, volumes

    result = vs.run(tmp_path, "NSXUSD", 3, reader=reader)
    assert result["costs"]["lab"]["survivors"] == []
