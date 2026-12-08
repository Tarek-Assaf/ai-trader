"""Price-action concepts as precise, deterministic, testable rules.

Each function reads candles and returns ``Event`` rows.  ``Event.index`` is the bar at which the
event is KNOWN (a swing needs its right-hand bars, a gap needs its third candle), never an earlier
bar, so nothing here looks ahead: running a function on the first ``k`` candles returns exactly the
events with ``index < k`` of the full run (tests prove it).  Direction is +1 for a bullish reading,
-1 for a bearish one.  These are research labels, not signals, and nothing here touches a broker.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from trader.analysis import indicators
from trader.data.resample import Candle

CONCEPTS = (
    "break_of_structure",
    "change_of_character",
    "liquidity_sweep",
    "fair_value_gap",
    "displacement",
    "order_block",
    "equal_highs",
    "equal_lows",
    "compression",
)


@dataclass(frozen=True)
class Event:
    concept: str
    index: int  # bar at which the event is known
    direction: int  # +1 bullish, -1 bearish
    strength: float  # unitless size, in ATRs where an ATR exists
    level: float | None = None  # the price the event is about, when it has one
    ref_index: int | None = None  # the earlier bar it refers to (swing, candle), when it has one


@dataclass(frozen=True)
class Swing:
    kind: str  # "high" or "low"
    index: int  # bar that is the extreme
    known: int  # first bar at which it is confirmed
    price: float


def swings(candles: Sequence[Candle], left: int = 2, right: int = 2) -> list[Swing]:
    """Swing highs and lows, each stamped with the bar at which it becomes known."""
    highs, lows = indicators.confirmed_swings(candles, left, right)
    found: list[Swing] = []
    for index in range(len(candles)):
        if highs[index] is not None:
            found.append(Swing("high", index, index + right, float(highs[index] or 0.0)))
        if lows[index] is not None:
            found.append(Swing("low", index, index + right, float(lows[index] or 0.0)))
    return sorted(found, key=lambda s: (s.known, s.index))


def _atr(candles: Sequence[Candle], period: int = 14) -> tuple[float | None, ...]:
    return indicators.atr(candles, period)


def _size(value: float, atr_value: float | None) -> float:
    return value / atr_value if atr_value else value


def structure(candles: Sequence[Candle], left: int = 2, right: int = 2) -> list[Event]:
    """Break of structure (with the trend) and change of character (against it).

    The trend is up after a close above the latest swing high and down after a close below the
    latest swing low.  A close through the swing in the trend's direction is a break of structure;
    a close through the opposite swing flips the trend and is a change of character.  Each swing
    is used once.
    """
    atrs = _atr(candles)
    pending = swings(candles, left, right)
    events: list[Event] = []
    high: Swing | None = None
    low: Swing | None = None
    used: set[tuple[str, int]] = set()
    trend = 0
    cursor = 0
    for i, candle in enumerate(candles):
        while cursor < len(pending) and pending[cursor].known <= i:
            swing = pending[cursor]
            if swing.kind == "high":
                high = swing
            else:
                low = swing
            cursor += 1
        if high is not None and ("high", high.index) not in used and candle.close > high.price:
            used.add(("high", high.index))
            concept = "break_of_structure" if trend >= 0 else "change_of_character"
            size = _size(candle.close - high.price, atrs[i])
            events.append(Event(concept, i, 1, size, high.price, high.index))
            trend = 1
        elif low is not None and ("low", low.index) not in used and candle.close < low.price:
            used.add(("low", low.index))
            concept = "break_of_structure" if trend <= 0 else "change_of_character"
            size = _size(low.price - candle.close, atrs[i])
            events.append(Event(concept, i, -1, size, low.price, low.index))
            trend = -1
    return events


def liquidity_sweeps(
    candles: Sequence[Candle], left: int = 2, right: int = 2, max_age: int = 1000
) -> list[Event]:
    """A wick takes out a known swing extreme but the bar closes back inside: stops were run.

    A sweep of a swing high is bearish (-1), a sweep of a swing low is bullish (+1).  Each swing can
    be swept once and is dropped after ``max_age`` bars, which keeps long histories linear.
    """
    atrs = _atr(candles)
    pending = swings(candles, left, right)
    live: list[Swing] = []
    events: list[Event] = []
    cursor = 0
    for i, candle in enumerate(candles):
        while cursor < len(pending) and pending[cursor].known <= i:
            live.append(pending[cursor])
            cursor += 1
        live = [swing for swing in live if i - swing.index <= max_age]
        for swing in list(live):
            if swing.kind == "high" and candle.high > swing.price:
                live.remove(swing)
                if candle.close < swing.price:
                    size = _size(candle.high - swing.price, atrs[i])
                    events.append(Event("liquidity_sweep", i, -1, size, swing.price, swing.index))
            elif swing.kind == "low" and candle.low < swing.price:
                live.remove(swing)
                if candle.close > swing.price:
                    size = _size(swing.price - candle.low, atrs[i])
                    events.append(Event("liquidity_sweep", i, 1, size, swing.price, swing.index))
    return events


def fair_value_gaps(candles: Sequence[Candle]) -> list[Event]:
    """Three-candle imbalance: the first candle's extreme and the third's do not overlap."""
    atrs = _atr(candles)
    events: list[Event] = []
    for i in range(2, len(candles)):
        first, third = candles[i - 2], candles[i]
        if third.low > first.high:
            gap = third.low - first.high
            events.append(Event("fair_value_gap", i, 1, _size(gap, atrs[i]), first.high, i - 2))
        elif third.high < first.low:
            gap = first.low - third.high
            events.append(Event("fair_value_gap", i, -1, _size(gap, atrs[i]), first.low, i - 2))
    return events


def displacement(
    candles: Sequence[Candle], atr_multiple: float = 1.5, body_fraction: float = 0.7
) -> list[Event]:
    """A candle with a range of at least ``atr_multiple`` ATRs and a body of most of that range.

    The ATR used is the one known BEFORE the candle, so the candle cannot inflate its own yardstick.
    """
    atrs = _atr(candles)
    events: list[Event] = []
    for i in range(1, len(candles)):
        reference = atrs[i - 1]
        candle = candles[i]
        span = candle.high - candle.low
        if not reference or span <= 0:
            continue
        body = abs(candle.close - candle.open)
        if span >= atr_multiple * reference and body >= body_fraction * span:
            direction = 1 if candle.close > candle.open else -1
            events.append(Event("displacement", i, direction, span / reference))
    return events


def order_blocks(candles: Sequence[Candle], lookback: int = 5) -> list[Event]:
    """The last opposite-colour candle before a displacement, as a zone to revisit.

    ``level`` is the block's far edge (low for a bullish block, high for a bearish one).
    """
    events: list[Event] = []
    for move in displacement(candles):
        start = max(0, move.index - lookback)
        for j in range(move.index - 1, start - 1, -1):
            candle = candles[j]
            opposite = (
                candle.close < candle.open if move.direction > 0 else candle.close > candle.open
            )
            if opposite:
                level = candle.low if move.direction > 0 else candle.high
                events.append(
                    Event("order_block", move.index, move.direction, move.strength, level, j)
                )
                break
    return events


def equal_levels(
    candles: Sequence[Candle], left: int = 2, right: int = 2, tolerance_atr: float = 0.1
) -> list[Event]:
    """Two swing highs (or lows) within a small fraction of an ATR: resting liquidity."""
    atrs = _atr(candles)
    events: list[Event] = []
    last: dict[str, Swing] = {}
    for swing in swings(candles, left, right):
        reference = atrs[swing.known]
        previous = last.get(swing.kind)
        if (
            previous is not None
            and reference
            and abs(swing.price - previous.price) <= tolerance_atr * reference
        ):
            concept = "equal_highs" if swing.kind == "high" else "equal_lows"
            direction = -1 if swing.kind == "high" else 1
            events.append(Event(concept, swing.known, direction, 1.0, swing.price, swing.index))
        last[swing.kind] = swing
    return events


def compression(candles: Sequence[Candle], window: int = 10, ratio: float = 0.6) -> list[Event]:
    """The last ``window`` bars together span less than ``ratio`` of ``window`` times the ATR."""
    atrs = _atr(candles)
    events: list[Event] = []
    inside = False
    for i in range(window, len(candles)):
        reference = atrs[i]
        if not reference:
            continue
        span = max(c.high for c in candles[i - window + 1 : i + 1]) - min(
            c.low for c in candles[i - window + 1 : i + 1]
        )
        now = span < ratio * reference * window**0.5 * 1.0
        if now and not inside:
            events.append(Event("compression", i, 0, span / reference))
        inside = now
    return events


def all_events(candles: Sequence[Candle]) -> list[Event]:
    """Every concept above, ordered by the bar at which it is known."""
    found = [
        *structure(candles),
        *liquidity_sweeps(candles),
        *fair_value_gaps(candles),
        *displacement(candles),
        *order_blocks(candles),
        *equal_levels(candles),
        *compression(candles),
    ]
    return sorted(found, key=lambda e: (e.index, e.concept, e.direction))
