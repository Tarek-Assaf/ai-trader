from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

from trader.analysis import concepts
from trader.data.resample import Candle

START = datetime(2024, 1, 2, 14, 30, tzinfo=UTC)


def bar(i: int, o: float, h: float, low: float, c: float) -> Candle:
    return Candle(START + timedelta(minutes=5 * i), o, h, low, c, 1.0, n_minutes=5)


def walk(count: int, seed: int = 7) -> list[Candle]:
    rng = random.Random(seed)
    price = 100.0
    candles: list[Candle] = []
    for i in range(count):
        step = rng.gauss(0, 0.6)
        o = price
        c = price + step
        h = max(o, c) + abs(rng.gauss(0, 0.3))
        low = min(o, c) - abs(rng.gauss(0, 0.3))
        candles.append(bar(i, o, h, low, c))
        price = c
    return candles


def test_fair_value_gap_bullish_and_bearish() -> None:
    up = [bar(0, 10, 11, 9, 10.5), bar(1, 10.5, 13, 10.4, 12.8), bar(2, 12.8, 14, 12.0, 13.5)]
    events = concepts.fair_value_gaps(up)
    assert [(e.index, e.direction, e.level) for e in events] == [(2, 1, 11)]
    down = [bar(0, 10, 11, 9, 9.5), bar(1, 9.5, 9.6, 7, 7.2), bar(2, 7.2, 8.0, 6, 6.5)]
    events = concepts.fair_value_gaps(down)
    assert [(e.index, e.direction, e.level) for e in events] == [(2, -1, 9)]
    overlap = [bar(0, 10, 11, 9, 10.5), bar(1, 10.5, 12, 10, 11.5), bar(2, 11.5, 12, 10.5, 11)]
    assert concepts.fair_value_gaps(overlap) == []


def test_swing_is_known_only_after_its_right_hand_bars() -> None:
    candles = [bar(0, 5, 6, 4, 5), bar(1, 5, 7, 5, 6), bar(2, 6, 10, 6, 9), bar(3, 9, 8, 6, 7)]
    candles += [bar(4, 7, 7.5, 5.5, 6), bar(5, 6, 6.5, 5, 5.5)]
    highs = [s for s in concepts.swings(candles) if s.kind == "high"]
    assert [(s.index, s.known, s.price) for s in highs] == [(2, 4, 10)]


def test_liquidity_sweep_needs_wick_through_and_close_back_inside() -> None:
    base = [
        bar(0, 5, 6, 4, 5),
        bar(1, 5, 7, 5, 6),
        bar(2, 6, 10, 6, 9),
        bar(3, 9, 8, 6, 7),
        bar(4, 7, 7.5, 5.5, 6),
    ]
    sweep = [*base, bar(5, 6, 11, 5.8, 9.5)]  # wick above 10, closes back below
    events = concepts.liquidity_sweeps(sweep)
    assert [(e.index, e.direction, e.level) for e in events] == [(5, -1, 10)]
    breakout = [*base, bar(5, 6, 11, 5.8, 10.5)]  # closes above: not a sweep
    assert concepts.liquidity_sweeps(breakout) == []


def test_structure_break_then_character_change() -> None:
    candles = [
        bar(0, 5, 6, 4, 5),
        bar(1, 5, 7, 5, 6),
        bar(2, 6, 10, 6, 9),
        bar(3, 9, 8, 6, 7),
        bar(4, 7, 7.5, 5.5, 6),
        bar(5, 6, 6.6, 5.2, 6.2),
        bar(6, 6.2, 11.5, 6.1, 11),  # closes above the 10 swing high: first break is bullish
        bar(7, 11, 11.2, 9, 9.5),
        bar(8, 9.5, 10, 8, 8.4),
        bar(9, 8.4, 9, 7.8, 8.8),
        bar(10, 8.8, 9.2, 4, 4.5),  # closes below the swing low (5.5): change of character
    ]
    events = [e for e in concepts.structure(candles) if e.concept != ""]
    assert events[0].index == 6 and events[0].direction == 1
    assert any(e.direction == -1 for e in events)


def test_displacement_uses_prior_atr_and_body_share() -> None:
    quiet = [bar(i, 100, 100.5, 99.5, 100.1) for i in range(16)]
    big = [*quiet, bar(16, 100, 103.2, 99.9, 103.0)]
    events = concepts.displacement(big)
    assert [(e.index, e.direction) for e in events] == [(16, 1)]
    wicky = [*quiet, bar(16, 100, 103.2, 96.0, 100.3)]
    assert concepts.displacement(wicky) == []


def test_order_block_is_last_opposite_candle_before_displacement() -> None:
    quiet = [bar(i, 100, 100.5, 99.5, 100.1) for i in range(14)]
    quiet += [bar(14, 100.2, 100.3, 99.4, 99.6)]  # last down candle
    quiet += [bar(15, 99.6, 99.9, 99.5, 99.8)]
    candles = [*quiet, bar(16, 99.8, 103.0, 99.7, 102.9)]
    events = concepts.order_blocks(candles)
    assert [(e.index, e.direction, e.ref_index) for e in events] == [(16, 1, 14)]
    assert events[0].level == 99.4


def test_equal_highs_within_tolerance() -> None:
    def peak(i: int, top: float) -> list[Candle]:
        return [
            bar(i, 5, 6, 4, 5),
            bar(i + 1, 5, 7, 5, 6),
            bar(i + 2, 6, top, 6, 9),
            bar(i + 3, 9, 8, 6, 7),
            bar(i + 4, 7, 7.5, 5.5, 6),
        ]

    warmup = [bar(i, 6, 6.6, 5.6, 6.1) for i in range(15)]
    candles = warmup + peak(15, 10) + peak(20, 10.02) + peak(25, 12)
    events = concepts.equal_levels(candles, tolerance_atr=0.1)
    highs = [e for e in events if e.concept == "equal_highs"]
    assert len(highs) == 1 and highs[0].ref_index == 22


def test_no_look_ahead_for_every_concept() -> None:
    candles = walk(400)
    for cut in (80, 150, 233, 399):
        full = concepts.all_events(candles)
        part = concepts.all_events(candles[:cut])
        assert part == [e for e in full if e.index < cut], cut


def test_events_are_deterministic_and_cover_concepts() -> None:
    candles = walk(600, seed=3)
    first = concepts.all_events(candles)
    assert first == concepts.all_events(candles)
    seen = {e.concept for e in first}
    assert {"fair_value_gap", "liquidity_sweep", "break_of_structure"} <= seen
    assert seen <= set(concepts.CONCEPTS)
