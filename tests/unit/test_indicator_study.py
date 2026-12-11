from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from trader.data.resample import Candle
from trader.discovery.indicator_study import (
    EMA_PERIODS,
    adx_events,
    anchored_vwap,
    anchored_vwap_equal,
    bollinger_events,
    ema_pair_cross_events,
    ema_vwap_cross_events,
    rejection_events,
    rsi_zone_events,
    session_vwap_equal,
    t323_events,
)


def _bars(values: list[float]) -> list[Candle]:
    start = datetime(2026, 1, 2, 14, 30, tzinfo=UTC)
    return [
        Candle(
            ts_utc=start + timedelta(minutes=index),
            open=value - 0.2,
            high=value + 0.5,
            low=value - 0.5,
            close=value,
            volume=10.0,
        )
        for index, value in enumerate(values)
    ]


def test_anchored_vwap_uses_new_york_open_and_resets() -> None:
    bars = [
        Candle(
            ts_utc=datetime(2026, 1, 2, 14, 29, tzinfo=UTC),
            open=9,
            high=11,
            low=9,
            close=10,
            volume=10,
        ),
        Candle(
            ts_utc=datetime(2026, 1, 2, 14, 30, tzinfo=UTC),
            open=19,
            high=21,
            low=19,
            close=20,
            volume=10,
        ),
        Candle(
            ts_utc=datetime(2026, 1, 2, 14, 31, tzinfo=UTC),
            open=29,
            high=31,
            low=29,
            close=30,
            volume=10,
        ),
    ]
    values = anchored_vwap(bars)
    assert values[0] == 10
    assert values[1] == 20
    assert values[2] == 25


def test_ema_vwap_cross_is_causal_on_prefix() -> None:
    values = [10, 9, 8, 9, 11, 12, 10, 8, 9, 13, 14, 12, 10, 15, 16, 14, 12, 17, 18, 16]
    bars = _bars(values)
    full = ema_vwap_cross_events(bars)
    prefix = ema_vwap_cross_events(bars[:15])
    full_prefix = [(e.concept, e.index, e.direction) for e in full if e.index < 15]
    short_prefix = [(e.concept, e.index, e.direction) for e in prefix]
    assert short_prefix == full_prefix


def test_t323_events_have_only_known_bar_indexes() -> None:
    bars = _bars([10 + ((index % 6) - 2) * 0.7 for index in range(80)])
    events = t323_events(bars)
    assert events
    assert all(0 <= event.index < len(bars) for event in events)
    assert all(
        event.concept.startswith(
            (
                "reject_",
                "ema_vwap_eq_cross_",
                "price_",
                "ema_cross_",
                "rsi_",
                "bollinger_",
                "adx_",
                "di_cross_",
            )
        )
        for event in events
    )


def test_equal_weight_levels_work_without_volume() -> None:
    bars = _bars([10, 12, 14])
    bars = [replace(bar, volume=0.0) for bar in bars]
    assert session_vwap_equal(bars) == (10.0, 11.0, 12.0)
    assert anchored_vwap_equal(bars) == (10.0, 11.0, 12.0)


def test_rejection_events_include_long_and_short_without_lookahead() -> None:
    long_bars = _bars([10.5] * 10 + [11.0])
    long_bars[-1] = replace(long_bars[-1], open=10.5, high=11.2, low=9.8, close=11.0)
    long_levels = [10.0] * len(long_bars)
    long_events = rejection_events(
        long_bars,
        level_name="vwap_eq",
        levels=long_levels,
        trend="level",
        trend_levels=long_levels,
    )
    assert any(event.concept == "reject_up_vwap_eq_trend2" for event in long_events)
    short_bars = _bars([9.5] * 10 + [9.0])
    short_bars[-1] = replace(short_bars[-1], open=9.5, high=11.0, low=8.8, close=9.0)
    short_levels = [10.0] * len(short_bars)
    short_events = rejection_events(
        short_bars,
        level_name="vwap_eq",
        levels=short_levels,
        trend="level",
        trend_levels=short_levels,
    )
    assert any(event.concept == "reject_down_vwap_eq_trend2" for event in short_events)


def test_t323_zero_volume_emits_equal_weight_events() -> None:
    long_bars = _bars([10 + index * 0.5 for index in range(12)])
    long_bars[-1] = replace(
        long_bars[-1],
        open=15.0,
        high=16.5,
        low=11.0,
        close=16.0,
        volume=0.0,
    )
    short_bars = _bars([20 - index * 0.5 for index in range(12)])
    short_bars[-1] = replace(
        short_bars[-1],
        open=15.0,
        high=19.0,
        low=13.5,
        close=14.0,
        volume=0.0,
    )
    cross_bars = [replace(bar, volume=0.0) for bar in _bars([10.0] * 10 + [20.0] * 5)]
    concepts = {
        event.concept for bars in (long_bars, short_bars, cross_bars) for event in t323_events(bars)
    }
    assert any(concept.startswith("reject_up_") and "vwap_eq" in concept for concept in concepts)
    assert any(concept.startswith("reject_down_") and "vwap_eq" in concept for concept in concepts)
    assert any(concept.startswith("reject_up_") and "avwap_eq" in concept for concept in concepts)
    assert any(concept.startswith("reject_down_") and "avwap_eq" in concept for concept in concepts)
    assert any(concept.startswith("ema_vwap_eq_cross_") for concept in concepts)


def test_t323_rejection_events_are_causal_on_prefix() -> None:
    bars = _bars([10 + ((index % 6) - 2) * 0.7 for index in range(80)])
    full = t323_events(bars)
    prefix = t323_events(bars[:50])
    full_prefix = [
        (event.concept, event.index, event.direction) for event in full if event.index < 50
    ]
    short_prefix = [(event.concept, event.index, event.direction) for event in prefix]
    assert short_prefix == full_prefix


def test_t329_grid_events_cover_indicators_and_are_causal() -> None:
    values = [
        100.0 + (index % 18) * 0.8 + (2.0 if (index // 18) % 2 else 0.0) for index in range(420)
    ]
    bars = _bars(values)
    full = t323_events(bars)
    prefix = t323_events(bars[:240])
    assert {(event.concept, event.index, event.direction) for event in prefix} == {
        (event.concept, event.index, event.direction) for event in full if event.index < 240
    }
    names = {event.concept for event in full}
    assert any(name.startswith("price_ema_") for name in names)
    assert any(name.startswith("ema_cross_") for name in names)
    assert any(name.startswith("ema_vwap_eq_cross_") for name in names)
    assert any(name.startswith("rsi_leave_") for name in names)
    assert any(name.startswith("bollinger_") for name in names)
    assert any(name.startswith("adx_") or name.startswith("di_cross_") for name in names)
    assert all(
        any(str(period) in name for period in EMA_PERIODS)
        for name in names
        if name.startswith("price_ema_")
    )


def test_t329_emits_price_vwap_cross_once() -> None:
    bars = _bars([10.0] * 12 + [12.0] * 12 + [9.0] * 12)
    events = t323_events(bars)
    keys = [(event.concept, event.index, event.direction) for event in events]
    assert any(concept == "price_vwap_eq_cross_up" for concept, _, _ in keys)
    assert any(concept == "price_vwap_eq_cross_down" for concept, _, _ in keys)
    assert len(keys) == len(set(keys))


def test_t329_indicator_helpers_reject_invalid_ema_order() -> None:
    bars = _bars([100.0 + index for index in range(30)])
    with pytest.raises(ValueError, match="fast_period"):
        ema_pair_cross_events(bars, fast_period=9, slow_period=5)
    assert isinstance(rsi_zone_events(bars), list)
    assert isinstance(bollinger_events(bars), list)
    assert isinstance(adx_events(bars), list)


def test_t323_skips_session_reset_cross_and_rejection() -> None:
    bars = _bars([10.0] * 10 + [12.0])
    bars[9] = replace(bars[9], ts_utc=datetime(2026, 1, 1, 23, 59, tzinfo=UTC))
    bars[10] = replace(
        bars[10],
        ts_utc=datetime(2026, 1, 2, 0, 0, tzinfo=UTC),
        open=11.5,
        high=12.5,
        low=9.5,
        close=12.0,
    )
    events = t323_events(bars)
    reset_concepts = {
        "ema_vwap_eq_cross_up_9",
        "ema_vwap_eq_cross_down_9",
        "reject_up_vwap_eq",
        "reject_down_vwap_eq",
        "reject_up_avwap_eq",
        "reject_down_avwap_eq",
    }
    assert not any(event.index == 10 and event.concept in reset_concepts for event in events)


def test_previous_side_variant_is_not_emitted_without_a_usable_previous_level() -> None:
    bars = _bars([10.5] * 12)
    bars[-1] = replace(bars[-1], open=10.5, high=11.2, low=9.8, close=11.0)
    levels = [10.0] * len(bars)
    reset_bar = len(bars) - 2

    def names(resets: frozenset[int], values: list[float | None]) -> set[str]:
        return {
            event.concept
            for event in rejection_events(
                bars,
                level_name="vwap_eq",
                levels=values,
                trend="level",
                trend_levels=levels,
                previous_side=True,
                reset_indices=resets,
            )
            if event.index == len(bars) - 1
        }

    assert "reject_up_vwap_eq_trend2_prev" in names(frozenset(), levels)
    assert not names(frozenset({reset_bar}), levels)
    missing = [*levels[:reset_bar], None, levels[-1]]
    assert not names(frozenset(), missing)


def test_t329_grid_off_keeps_only_the_first_slice() -> None:
    bars = _bars([100.0 + (index % 18) * 0.8 for index in range(420)])
    full = {(e.concept, e.index, e.direction) for e in t323_events(bars)}
    first = {(e.concept, e.index, e.direction) for e in t323_events(bars, grid=False)}
    assert first == {
        key
        for key in full
        if key[0].startswith("reject_")
        or (key[0].startswith("ema_vwap_eq_cross_") and key[0].endswith("_9"))
    }
    assert first < full
