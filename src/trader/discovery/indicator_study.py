"""Causal indicator reaction events for the T-323 read-only study.

The functions in this module only use values available at the closing bar of an event.
They are research labels, not trading signals and have no broker or settings access.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from trader.analysis import indicators
from trader.analysis.concepts import Event
from trader.data.resample import Candle

EMA_PERIODS = (5, 9, 13, 21, 34, 50, 100, 200)
RSI_PERIOD = 14
BOLLINGER_PERIOD = 20
BOLLINGER_DEVIATIONS = 2.0
ADX_PERIOD = 14


def _anchor_day(stamp: datetime, zone: ZoneInfo, anchor: time) -> object:
    """Return the local date of the current NY-open anchored session."""
    local = stamp.astimezone(zone)
    day = local.date()
    if local.timetz().replace(tzinfo=None) < anchor:
        day -= timedelta(days=1)
    return day


def anchored_vwap(
    candles: Sequence[Candle],
    *,
    anchor_timezone: str = "America/New_York",
    anchor_hour: int = 9,
    anchor_minute: int = 30,
) -> tuple[float | None, ...]:
    """VWAP reset at each New York 09:30 open, without look-ahead."""
    if not 0 <= anchor_hour <= 23 or not 0 <= anchor_minute <= 59:
        raise ValueError("anchor time is invalid")
    zone = ZoneInfo(anchor_timezone)
    anchor = time(anchor_hour, anchor_minute)
    result: list[float | None] = [None] * len(candles)
    current_day: object = None
    price_volume = 0.0
    volume = 0.0
    for index, candle in enumerate(candles):
        day = _anchor_day(candle.ts_utc, zone, anchor)
        if day != current_day:
            current_day = day
            price_volume = 0.0
            volume = 0.0
        if candle.volume < 0:
            raise ValueError("volume must be non-negative")
        typical = (candle.high + candle.low + candle.close) / 3.0
        price_volume += typical * candle.volume
        volume += candle.volume
        if volume > 0:
            result[index] = price_volume / volume
    return tuple(result)


def session_vwap_equal(candles: Sequence[Candle]) -> tuple[float | None, ...]:
    """Equal-weight typical-price average reset at each UTC day.

    HistData volume is unavailable, so this is a study-only VWAP proxy.
    """
    result: list[float | None] = [None] * len(candles)
    current_day: object = None
    total = 0.0
    count = 0
    for index, candle in enumerate(candles):
        day = candle.ts_utc.date()
        if day != current_day:
            current_day = day
            total = 0.0
            count = 0
        total += (candle.high + candle.low + candle.close) / 3.0
        count += 1
        result[index] = total / count
    return tuple(result)


def anchored_vwap_equal(
    candles: Sequence[Candle],
    *,
    anchor_timezone: str = "America/New_York",
    anchor_hour: int = 9,
    anchor_minute: int = 30,
) -> tuple[float | None, ...]:
    """Equal-weight typical-price average reset at each anchored NY open."""
    if not 0 <= anchor_hour <= 23 or not 0 <= anchor_minute <= 59:
        raise ValueError("anchor time is invalid")
    zone = ZoneInfo(anchor_timezone)
    anchor = time(anchor_hour, anchor_minute)
    result: list[float | None] = [None] * len(candles)
    current_day: object = None
    total = 0.0
    count = 0
    for index, candle in enumerate(candles):
        day = _anchor_day(candle.ts_utc, zone, anchor)
        if day != current_day:
            current_day = day
            total = 0.0
            count = 0
        total += (candle.high + candle.low + candle.close) / 3.0
        count += 1
        result[index] = total / count
    return tuple(result)


def _utc_reset_indices(candles: Sequence[Candle]) -> frozenset[int]:
    return frozenset(
        index
        for index in range(1, len(candles))
        if candles[index].ts_utc.date() != candles[index - 1].ts_utc.date()
    )


def _anchored_reset_indices(
    candles: Sequence[Candle],
    *,
    anchor_timezone: str,
    anchor_hour: int,
    anchor_minute: int,
) -> frozenset[int]:
    zone = ZoneInfo(anchor_timezone)
    anchor = time(anchor_hour, anchor_minute)
    return frozenset(
        index
        for index in range(1, len(candles))
        if _anchor_day(candles[index].ts_utc, zone, anchor)
        != _anchor_day(candles[index - 1].ts_utc, zone, anchor)
    )


def _trend_ok(
    candles: Sequence[Candle],
    levels: Sequence[float | None],
    ema21: Sequence[float | None],
    index: int,
    direction: int,
    trend: str,
    trend_levels: Sequence[float | None] | None = None,
) -> bool:
    if trend == "ema21":
        if index < 10:
            return False
        current = ema21[index]
        previous = ema21[index - 10]
        if current is None or previous is None:
            return False
        slope = current - previous
        return (
            candles[index].close > current and slope > 0
            if direction > 0
            else candles[index].close < current and slope < 0
        )
    if trend != "level":
        raise ValueError("trend must be ema21 or level")
    reference = trend_levels if trend_levels is not None else levels
    start = max(0, index - 9)
    window = reference[start : index + 1]
    if any(value is None for value in window):
        return False
    return all(
        candles[position].close > value if direction > 0 else candles[position].close < value
        for position, value in zip(range(start, index + 1), window, strict=True)
        if value is not None
    )


def rejection_events(
    candles: Sequence[Candle],
    *,
    level_name: str,
    levels: Sequence[float | None],
    trend: str = "ema21",
    ema21: Sequence[float | None] | None = None,
    previous_side: bool = False,
    trend_levels: Sequence[float | None] | None = None,
    reset_indices: frozenset[int] | None = None,
) -> list[Event]:
    """Stamp wick-and-close rejection events at the rejecting candle's close."""
    if len(levels) != len(candles):
        raise ValueError("levels and candles must have equal length")
    if ema21 is None:
        ema21 = indicators.ema([candle.close for candle in candles], 21)
    if len(ema21) != len(candles):
        raise ValueError("ema21 and candles must have equal length")
    events: list[Event] = []
    for index, candle in enumerate(candles):
        if reset_indices is not None and index in reset_indices:
            continue
        level = levels[index]
        if level is None or not _trend_ok(candles, levels, ema21, index, 1, trend, trend_levels):
            long_ok = False
        else:
            long_ok = candle.low <= level and candle.close > level and candle.close > candle.open
        if level is None or not _trend_ok(candles, levels, ema21, index, -1, trend, trend_levels):
            short_ok = False
        else:
            short_ok = candle.high >= level and candle.close < level and candle.close < candle.open
        if previous_side:
            # No usable previous level (series start, warm-up, or the first bar of a reset line,
            # whose level is only its own typical price) means the condition cannot be met.
            previous = None
            if index > 0 and (reset_indices is None or index - 1 not in reset_indices):
                previous = levels[index - 1]
            long_ok = long_ok and previous is not None and candles[index - 1].close > previous
            short_ok = short_ok and previous is not None and candles[index - 1].close < previous
        suffix = "_trend2" if trend == "level" else ""
        suffix += "_prev" if previous_side else ""
        if long_ok:
            events.append(Event(f"reject_up_{level_name}{suffix}", index, 1, 1.0, level))
        if short_ok:
            events.append(Event(f"reject_down_{level_name}{suffix}", index, -1, 1.0, level))
    return events


def ema_vwap_cross_events(
    candles: Sequence[Candle],
    *,
    period: int = 9,
    vwap: Sequence[float | None] | None = None,
    level_name: str = "vwap",
    reset_indices: frozenset[int] | None = None,
) -> list[Event]:
    """Stamp EMA(period)/session-VWAP crosses at the closing bar."""
    if period < 1:
        raise ValueError("period must be positive")
    levels = tuple(vwap) if vwap is not None else indicators.session_vwap(candles)
    if len(levels) != len(candles):
        raise ValueError("vwap and candles must have equal length")
    ema = indicators.ema([candle.close for candle in candles], period)
    events: list[Event] = []
    for index in range(1, len(candles)):
        if reset_indices is not None and index in reset_indices:
            continue
        previous_ema, current_ema = ema[index - 1], ema[index]
        previous_vwap, current_vwap = levels[index - 1], levels[index]
        if any(value is None for value in (previous_ema, current_ema, previous_vwap, current_vwap)):
            continue
        assert previous_ema is not None
        assert current_ema is not None
        assert previous_vwap is not None
        assert current_vwap is not None
        before = previous_ema - previous_vwap
        after = current_ema - current_vwap
        if before <= 0 < after:
            events.append(
                Event(
                    f"ema_{level_name}_cross_up_{period}",
                    index,
                    1,
                    1.0,
                    current_vwap,
                )
            )
        elif before >= 0 > after:
            events.append(
                Event(
                    f"ema_{level_name}_cross_down_{period}",
                    index,
                    -1,
                    1.0,
                    current_vwap,
                )
            )
    return events


def _cross_events(
    candles: Sequence[Candle],
    levels: Sequence[float | None],
    *,
    name: str,
    reset_indices: frozenset[int] | None = None,
) -> list[Event]:
    """Stamp close/level crosses using only the current and previous bar."""
    if len(levels) != len(candles):
        raise ValueError("levels and candles must have equal length")
    events: list[Event] = []
    for index in range(1, len(candles)):
        if reset_indices is not None and index in reset_indices:
            continue
        previous, current = levels[index - 1], levels[index]
        if previous is None or current is None:
            continue
        before = candles[index - 1].close - previous
        after = candles[index].close - current
        if before <= 0 < after:
            events.append(Event(f"price_{name}_cross_up", index, 1, 1.0, current))
        elif before >= 0 > after:
            events.append(Event(f"price_{name}_cross_down", index, -1, 1.0, current))
    return events


def ema_pair_cross_events(
    candles: Sequence[Candle],
    *,
    fast_period: int,
    slow_period: int,
) -> list[Event]:
    """Stamp causal crosses between two EMA periods."""
    if fast_period >= slow_period:
        raise ValueError("fast_period must be less than slow_period")
    closes = [candle.close for candle in candles]
    fast, slow = indicators.ema(closes, fast_period), indicators.ema(closes, slow_period)
    events: list[Event] = []
    for index in range(1, len(candles)):
        if any(
            value is None for value in (fast[index - 1], fast[index], slow[index - 1], slow[index])
        ):
            continue
        previous_fast, current_fast = fast[index - 1], fast[index]
        previous_slow, current_slow = slow[index - 1], slow[index]
        assert (
            previous_fast is not None
            and current_fast is not None
            and previous_slow is not None
            and current_slow is not None
        )
        before = previous_fast - previous_slow
        after = current_fast - current_slow
        if before <= 0 < after:
            events.append(
                Event(f"ema_cross_up_{fast_period}_{slow_period}", index, 1, 1.0, slow[index])
            )
        elif before >= 0 > after:
            events.append(
                Event(f"ema_cross_down_{fast_period}_{slow_period}", index, -1, 1.0, slow[index])
            )
    return events


def rsi_zone_events(candles: Sequence[Candle], *, period: int = RSI_PERIOD) -> list[Event]:
    """Stamp RSI exits from the 30/70 zones at the closing bar."""
    values = indicators.rsi([candle.close for candle in candles], period)
    events: list[Event] = []
    for index in range(1, len(candles)):
        previous, current = values[index - 1], values[index]
        if previous is None or current is None:
            continue
        if previous < 30 <= current:
            events.append(Event(f"rsi_leave_30_up_{period}", index, 1, 1.0, current))
        elif previous > 70 >= current:
            events.append(Event(f"rsi_leave_70_down_{period}", index, -1, 1.0, current))
    return events


def bollinger_events(
    candles: Sequence[Candle],
    *,
    period: int = BOLLINGER_PERIOD,
    deviations: float = BOLLINGER_DEVIATIONS,
) -> list[Event]:
    """Stamp first touches and closes outside the causal Bollinger bands."""
    bands = indicators.bollinger([candle.close for candle in candles], period, deviations)
    events: list[Event] = []
    for index, candle in enumerate(candles):
        band = bands[index]
        if band.lower is None or band.upper is None:
            continue
        previous = bands[index - 1] if index else band
        lower_touch = candle.low <= band.lower and (
            index == 0 or previous.lower is None or candles[index - 1].low > previous.lower
        )
        upper_touch = candle.high >= band.upper and (
            index == 0 or previous.upper is None or candles[index - 1].high < previous.upper
        )
        if lower_touch:
            events.append(
                Event(f"bollinger_touch_lower_{period}_{deviations:g}", index, 1, 1.0, band.lower)
            )
        if upper_touch:
            events.append(
                Event(f"bollinger_touch_upper_{period}_{deviations:g}", index, -1, 1.0, band.upper)
            )
        previous_lower = bands[index - 1].lower if index else None
        previous_upper = bands[index - 1].upper if index else None
        if (
            index
            and previous_lower is not None
            and candles[index - 1].close >= previous_lower
            and candle.close < band.lower
        ):
            events.append(
                Event(f"bollinger_close_below_{period}_{deviations:g}", index, -1, 1.0, band.lower)
            )
        if (
            index
            and previous_upper is not None
            and candles[index - 1].close <= previous_upper
            and candle.close > band.upper
        ):
            events.append(
                Event(f"bollinger_close_above_{period}_{deviations:g}", index, 1, 1.0, band.upper)
            )
    return events


def _dmi(
    candles: Sequence[Candle], period: int = ADX_PERIOD
) -> tuple[tuple[float | None, ...], tuple[float | None, ...]]:
    """Return causal Wilder +DI/-DI values matching the ADX implementation."""
    if not candles:
        return (), ()
    ranges = indicators.true_range(candles)
    plus_dm = [0.0]
    minus_dm = [0.0]
    for previous, current in zip(candles[:-1], candles[1:], strict=True):
        up = current.high - previous.high
        down = previous.low - current.low
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
    plus: list[float | None] = [None] * len(candles)
    minus: list[float | None] = [None] * len(candles)
    if len(candles) < period:
        return tuple(plus), tuple(minus)
    smoothed_range = sum(ranges[:period])
    smoothed_plus = sum(plus_dm[:period])
    smoothed_minus = sum(minus_dm[:period])
    for index in range(period - 1, len(candles)):
        if index >= period:
            smoothed_range += ranges[index] - smoothed_range / period
            smoothed_plus += plus_dm[index] - smoothed_plus / period
            smoothed_minus += minus_dm[index] - smoothed_minus / period
        if smoothed_range > 0:
            plus[index] = 100.0 * smoothed_plus / smoothed_range
            minus[index] = 100.0 * smoothed_minus / smoothed_range
    return tuple(plus), tuple(minus)


def adx_events(candles: Sequence[Candle], *, period: int = ADX_PERIOD) -> list[Event]:
    """Stamp ADX threshold transitions and +DI/-DI crosses."""
    adx = indicators.adx(candles, period)
    plus, minus = _dmi(candles, period)
    events: list[Event] = []
    for index in range(1, len(candles)):
        previous_adx, current_adx = adx[index - 1], adx[index]
        if previous_adx is not None and current_adx is not None:
            for threshold in (20, 25):
                if previous_adx < threshold <= current_adx:
                    direction = 1 if (plus[index] or 0) >= (minus[index] or 0) else -1
                    events.append(
                        Event(f"adx_above_{threshold}_{period}", index, direction, 1.0, current_adx)
                    )
                elif previous_adx >= threshold > current_adx:
                    direction = 1 if (plus[index] or 0) >= (minus[index] or 0) else -1
                    events.append(
                        Event(f"adx_below_{threshold}_{period}", index, direction, 1.0, current_adx)
                    )
        if all(
            value is not None
            for value in (plus[index - 1], plus[index], minus[index - 1], minus[index])
        ):
            previous_plus, current_plus = plus[index - 1], plus[index]
            previous_minus, current_minus = minus[index - 1], minus[index]
            assert (
                previous_plus is not None
                and current_plus is not None
                and previous_minus is not None
                and current_minus is not None
            )
            before = previous_plus - previous_minus
            after = current_plus - current_minus
            if before <= 0 < after:
                events.append(Event(f"di_cross_up_{period}", index, 1, 1.0, plus[index]))
            elif before >= 0 > after:
                events.append(Event(f"di_cross_down_{period}", index, -1, 1.0, minus[index]))
    return events


def t323_events(candles: Sequence[Candle], *, grid: bool = True) -> list[Event]:
    """All causal T-323 indicator events for the read-only research study.

    ``grid=False`` keeps only the first slice (rejections and the EMA-9/VWAP crosses).
    """
    if not candles:
        return []
    closes = [candle.close for candle in candles]
    ema9 = indicators.ema(closes, 9)
    ema21 = indicators.ema(closes, 21)
    # HistData has no volume: this is an equal-weight average, not true VWAP.
    vwap_eq = session_vwap_equal(candles)
    avwap_eq = anchored_vwap_equal(candles)
    vwap_resets = _utc_reset_indices(candles)
    avwap_resets = _anchored_reset_indices(
        candles,
        anchor_timezone="America/New_York",
        anchor_hour=9,
        anchor_minute=30,
    )
    events: list[Event] = []
    for name, levels, reset_indices in (
        ("ema9", ema9, None),
        ("vwap_eq", vwap_eq, vwap_resets),
        ("avwap_eq", avwap_eq, avwap_resets),
    ):
        for trend in ("ema21", "level"):
            for previous in (False, True):
                events.extend(
                    rejection_events(
                        candles,
                        level_name=name,
                        levels=levels,
                        trend=trend,
                        ema21=ema21,
                        previous_side=previous,
                        trend_levels=vwap_eq if trend == "level" else None,
                        reset_indices=reset_indices,
                    )
                )
    # Remaining grid events from T-329 Part 2.  Every series is computed from
    # values available at or before the event bar; no future confirmation is used.
    for period in EMA_PERIODS if grid else (9,):
        ema = indicators.ema(closes, period)
        if grid:
            events.extend(_cross_events(candles, ema, name=f"ema_{period}"))
        events.extend(
            ema_vwap_cross_events(
                candles,
                period=period,
                vwap=vwap_eq,
                level_name="vwap_eq",
                reset_indices=vwap_resets,
            )
        )
    if not grid:
        return sorted(events, key=lambda event: (event.index, event.concept, event.direction))
    events.extend(_cross_events(candles, vwap_eq, name="vwap_eq", reset_indices=vwap_resets))
    for index, fast_period in enumerate(EMA_PERIODS):
        for slow_period in EMA_PERIODS[index + 1 :]:
            events.extend(
                ema_pair_cross_events(candles, fast_period=fast_period, slow_period=slow_period)
            )
    events.extend(rsi_zone_events(candles))
    events.extend(bollinger_events(candles))
    events.extend(adx_events(candles))
    return sorted(events, key=lambda event: (event.index, event.concept, event.direction))
