"""Reproducible, read-only T-323 study harness.

This command is deliberately a small frame-specific wrapper around the checked-in
indicator and market-study code.  It never imports broker, execution, settings or
promotion modules and it never writes under ``config/``.  The output contains both
the reaction rows and the owner's flip/stop model so a study can be rerun without
an ad-hoc ``/tmp`` script.

Example (on the research VM)::

    python scripts/research/t323_study.py \
        --lake /workspace/data/lake --holdout /workspace/data/holdout \
        --out-dir /workspace/state/discovery/t323

The default run covers NSXUSD and XAUUSD on 3m and 5m, the 2020-2023 and
2024-2025 year splits, and costs of 4 and 6 points.  All figures are research
only; no strategy is promoted from this output.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from trader.analysis import indicators
from trader.analysis.concepts import Event
from trader.data.resample import Candle
from trader.discovery.indicator_study import (
    anchored_vwap_equal,
    session_vwap_equal,
    t323_events,
)
from trader.discovery.market_study import (
    CONTROL_DRAWS,
    MIN_EVENTS,
    MIN_YEAR_EVENTS,
    MIN_Z,
    _control_pool,
    _event_session,
    _moves,
    plain_trade_table,
)

HORIZONS = (6, 12, 36)
EXIT_MINUTES = (18, 36, 54, 108)
EXIT_RULES = (
    "flip",
    "S1",
    "S2",
    "time_18",
    "time_36",
    "time_54",
    "time_108",
    "target_1R",
    "target_2R",
)
DEFAULT_INSTRUMENTS = ("NSXUSD", "XAUUSD")
DEFAULT_TIMEFRAMES = (3, 5)
DEFAULT_SPLITS = ((2020, 2023), (2024, 2025))
DEFAULT_COSTS_BY_INSTRUMENT = {
    "NSXUSD": (4.0, 6.0),
    "XAUUSD": (1.6, 2.4),
}
WARMUP_BARS = 250
NO_VOLUME_NOTE = "HistData has no volume: this is an equal-weight average, not true VWAP."


def costs_for(instrument: str, override: tuple[float, ...] | None) -> tuple[float, ...]:
    """Return explicit or instrument-specific costs; reject unknown instruments."""
    if override is not None:
        return override
    try:
        return DEFAULT_COSTS_BY_INSTRUMENT[instrument]
    except KeyError:
        raise ValueError(f"no default study costs configured for {instrument}") from None


def parse_year_splits(value: str) -> tuple[tuple[int, int], ...]:
    """Parse comma-separated inclusive year ranges such as ``2020-2023,2024-2025``."""
    result: list[tuple[int, int]] = []
    for raw in value.split(","):
        parts = raw.strip().split("-", 1)
        if len(parts) != 2:
            raise ValueError(f"invalid year split: {raw!r}")
        start, end = (int(part) for part in parts)
        if start < 1970 or end < start:
            raise ValueError(f"invalid year split: {raw!r}")
        result.append((start, end))
    if not result:
        raise ValueError("at least one year split is required")
    return tuple(result)


def parse_numbers(value: str, *, cast: type[int] | type[float]) -> tuple[int | float, ...]:
    """Parse a comma-separated list while rejecting booleans and non-finite values."""
    values: list[int | float] = []
    for raw in value.split(","):
        item = cast(raw.strip())
        if isinstance(item, float) and not math.isfinite(item):
            raise ValueError(f"non-finite number: {raw!r}")
        values.append(item)
    if not values:
        raise ValueError("at least one number is required")
    return tuple(values)


def split_window(
    candles: Sequence[Candle],
    years: tuple[int, int],
    *,
    warmup_bars: int = WARMUP_BARS,
) -> tuple[Candle, ...]:
    """Return one year window with bounded indicator warm-up before its first year.

    The report records the requested measured years separately.  Warm-up bars are
    included only to initialize EMA/session state; events outside the requested
    years are excluded by :func:`study_window`.
    """
    start_year, end_year = years
    indexes = [
        index
        for index, candle in enumerate(candles)
        if start_year <= candle.ts_utc.year <= end_year
    ]
    if not indexes:
        return ()
    first = max(0, indexes[0] - max(0, warmup_bars))
    return tuple(candles[first : indexes[-1] + 1])


def _in_years(stamp: datetime, years: tuple[int, int]) -> bool:
    return years[0] <= stamp.year <= years[1]


def _session(stamp: datetime) -> str:
    minutes = stamp.hour * 60 + stamp.minute
    if minutes < 8 * 60:
        return "Asia"
    if minutes < 13 * 60 + 30:
        return "London"
    if minutes < 17 * 60:
        return "New York open"
    return "New York afternoon"


def reaction_verdict(row: dict[str, Any], definition_count: int) -> str:
    """Classify a training-window row using addendum 4's four-year rule."""
    base = (
        int(row["events"]) >= MIN_EVENTS
        and float(row["mean_atr"]) > 0
        and float(row["z"]) >= MIN_Z
        and int(row["years_measured"]) >= 4
        and int(row["years_positive"]) >= 3
    )
    if not base:
        return "noise"
    adjusted = MIN_Z + math.sqrt(2 * math.log(max(1, definition_count)))
    return "survives" if float(row["z"]) >= adjusted else "tentative"


def _as_row(value: Any) -> dict[str, Any]:
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict

        return asdict(value)
    return dict(value)


def _study_reactions(
    candles: Sequence[Candle],
    instrument: str,
    *,
    cost_points: float,
    years: tuple[int, int],
    min_events: int = MIN_EVENTS,
) -> list[dict[str, Any]]:
    """Measure only events in ``years`` while retaining warm-up indicator state."""
    from trader.analysis import indicators

    atrs = indicators.atr(candles, 14)
    rng = random.Random(1)
    valid = [i for i, candle in enumerate(candles) if _in_years(candle.ts_utc, years) and atrs[i]]
    groups: dict[tuple[str, int, str], list[int]] = {}
    for event in t323_events(candles):
        if not _in_years(candles[event.index].ts_utc, years):
            continue
        key = (event.concept, event.direction, _event_session(event, candles))
        groups.setdefault(key, []).append(event.index)
    found: list[dict[str, Any]] = []
    for (concept, direction, session), indexes in sorted(groups.items()):
        for horizon in HORIZONS:
            values = [
                (index, value)
                for index in indexes
                if (value := _moves(candles, atrs, index, direction, horizon, cost_points))
                is not None
            ]
            if len(values) < min_events:
                continue
            moves = [value for _, value in values]
            pool = _control_pool(candles, valid, session, horizon)
            if not pool:
                continue
            controls: list[float] = []
            for _ in range(CONTROL_DRAWS):
                picks = rng.sample(pool, min(len(moves), len(pool)))
                sample = [
                    value
                    for index in picks
                    if (value := _moves(candles, atrs, index, direction, horizon, cost_points))
                    is not None
                ]
                if sample:
                    controls.append(sum(sample) / len(sample))
            if not controls:
                continue
            mean = sum(moves) / len(moves)
            control = sum(controls) / len(controls)
            spread = (
                math.sqrt(sum((item - control) ** 2 for item in controls) / len(controls)) or 1e-9
            )
            by_year: dict[int, list[float]] = {}
            for index, value in values:
                by_year.setdefault(candles[index].ts_utc.year, []).append(value)
            measured = {
                year: items for year, items in by_year.items() if len(items) >= MIN_YEAR_EVENTS
            }
            row = {
                "instrument": instrument,
                "concept": concept,
                "direction": direction,
                "horizon_bars": horizon,
                "events": len(moves),
                "mean_atr": round(mean, 4),
                "hit_rate": round(sum(value > 0 for value in moves) / len(moves), 4),
                "control_mean": round(control, 4),
                "z": round((mean - control) / spread, 2),
                "years_measured": len(measured),
                "years_positive": sum(sum(items) > 0 for items in measured.values()),
                "session": session,
            }
            row["year_metrics"] = {
                str(year): {"events": len(items), "mean_atr": round(sum(items) / len(items), 4)}
                for year, items in sorted(measured.items())
            }
            found.append(row)
    return found


def _owner_exit_rows(
    candles: Sequence[Candle],
    events: Iterable[Event],
    *,
    instrument: str,
    cost_points: float,
    years: tuple[int, int],
) -> dict[str, Any]:
    """Simulate the owner's signal-flip/stop model for every T-323 event.

    S1 is the rejected level and S2 is entry/break-even.  A stop is checked
    before a flip on the same bar; otherwise the position closes on a flip or
    at the end of the UTC day.  This is a study table, not an execution path.
    """
    closes = [candle.close for candle in candles]
    ema9 = indicators.ema(closes, 9)
    vwap = session_vwap_equal(candles)
    avwap = anchored_vwap_equal(candles)
    rows: dict[tuple[str, int, str, str, int], dict[str, Any]] = {}
    gap_skipped = 0
    gap_skipped_by_year: dict[str, int] = {}
    for event in events:
        if event.index + 1 >= len(candles) or not _in_years(candles[event.index].ts_utc, years):
            continue
        entry_index = event.index + 1
        entry = candles[entry_index].open
        level = event.level
        if level is None:
            continue
        session = _session(candles[event.index].ts_utc)
        is_cross = event.concept.startswith("ema_vwap_eq_cross_")
        for stop_mode, stop in (("S1", float(level)), ("S2", float(entry))):
            if event.direction > 0 and stop > entry:
                if stop_mode == "S1":
                    gap_skipped += 1
                    year = str(candles[event.index].ts_utc.year)
                    gap_skipped_by_year[year] = gap_skipped_by_year.get(year, 0) + 1
                continue
            if event.direction < 0 and stop < entry:
                if stop_mode == "S1":
                    gap_skipped += 1
                    year = str(candles[event.index].ts_utc.year)
                    gap_skipped_by_year[year] = gap_skipped_by_year.get(year, 0) + 1
                continue
            exit_index = len(candles) - 1
            reason = "cap"
            for index in range(entry_index, len(candles)):
                bar = candles[index]
                # S1 and the flip are live from the entry bar. Only S2 (stop at the entry
                # price) waits for the next bar, because every entry bar touches its open.
                if stop_mode == "S1" or index > entry_index:
                    if event.direction > 0 and bar.low <= stop:
                        exit_index, reason = index, "stop"
                        break
                    if event.direction < 0 and bar.high >= stop:
                        exit_index, reason = index, "stop"
                        break
                flip = False
                if "ema9" in event.concept:
                    line = ema9[index]
                elif "avwap_eq" in event.concept:
                    line = avwap[index]
                else:
                    line = vwap[index]
                if is_cross and ema9[index] is not None and line is not None:
                    diff = ema9[index] - line
                    flip = diff <= 0 if event.direction > 0 else diff >= 0
                elif not is_cross and line is not None:
                    flip = bar.close <= line if event.direction > 0 else bar.close >= line
                if flip:
                    exit_index, reason = index, "flip"
                    break
                if (
                    index + 1 >= len(candles)
                    or candles[index + 1].ts_utc.date() != bar.ts_utc.date()
                ):
                    exit_index, reason = index, "cap"
                    break
            if reason == "stop":
                stop_bar = candles[exit_index]
                if event.direction > 0:
                    exit_price = stop_bar.open if stop_bar.open < stop else stop
                else:
                    exit_price = stop_bar.open if stop_bar.open > stop else stop
            else:
                exit_price = candles[exit_index].close
            pnl = (exit_price - entry) * event.direction - cost_points
            key = (
                event.concept,
                event.direction,
                session,
                stop_mode,
                candles[event.index].ts_utc.year,
            )
            row = rows.setdefault(
                key,
                {
                    "instrument": instrument,
                    "concept": event.concept,
                    "direction": event.direction,
                    "session": session,
                    "stop_mode": stop_mode,
                    "year": candles[event.index].ts_utc.year,
                    "trades": 0,
                    "wins": 0,
                    "gross_profit": 0.0,
                    "gross_loss": 0.0,
                    "net": 0.0,
                    "bars_held": 0,
                    "exit_flip": 0,
                    "exit_stop": 0,
                    "exit_cap": 0,
                },
            )
            row["trades"] += 1
            row["wins"] += int(pnl > 0)
            row["gross_profit"] += max(0.0, pnl)
            row["gross_loss"] += min(0.0, pnl)
            row["net"] += pnl
            row["bars_held"] += exit_index - entry_index + 1
            row[f"exit_{reason}"] += 1
    for row in rows.values():
        loss = abs(float(row["gross_loss"]))
        row["profit_factor"] = round(float(row["gross_profit"]) / loss, 4) if loss else None
        row["win_rate"] = round(int(row["wins"]) / int(row["trades"]), 4) if row["trades"] else 0.0
        row["avg_bars_held"] = round(int(row["bars_held"]) / int(row["trades"]), 3)
        for field in ("gross_profit", "gross_loss", "net"):
            row[field] = round(float(row[field]), 4)
        del row["bars_held"]
    return {
        "rows": sorted(
            rows.values(),
            key=lambda row: (
                row["concept"],
                row["direction"],
                row["session"],
                row["stop_mode"],
                row["year"],
            ),
        ),
        "s1_gap_skipped": gap_skipped,
        "s1_gap_skipped_by_year": gap_skipped_by_year,
    }


def _exit_line(
    event: Event,
    index: int,
    ema9: Sequence[float | None],
    vwap: Sequence[float | None],
    avwap: Sequence[float | None],
) -> float | None:
    """Return the causal flip line used by the owner's entry concept."""
    if "ema9" in event.concept:
        return ema9[index]
    if "avwap_eq" in event.concept:
        return avwap[index]
    return vwap[index]


def _exit_study(
    candles: Sequence[Candle],
    events: Iterable[Event],
    *,
    instrument: str,
    timeframe: int,
    cost_points: float,
    years: tuple[int, int],
    eligible_keys: set[tuple[str, int, str]] | None = None,
    include_trade_records: bool = False,
) -> dict[str, Any]:
    """Compare the registered exit rules on the same eligible T-323 entries.

    S1 is the rejected-level stop and S2 is entry/break-even. Target exits use
    S1 as their protective stop. Stops have strict same-bar precedence over a
    target or flip; a gap through a stop is filled at the bar open. S2 arms on
    the bar after entry, avoiding an artificial entry-bar stop. The end of the
    UTC trading day is an explicit cap.
    """
    closes = [candle.close for candle in candles]
    ema9 = indicators.ema(closes, 9)
    vwap = session_vwap_equal(candles)
    avwap = anchored_vwap_equal(candles)
    atrs = indicators.atr(candles, 14)
    rows: dict[tuple[str, int, str, str, int], dict[str, Any]] = {}
    excursions: dict[tuple[str, int, str, int, int], list[tuple[float, float]]] = {}
    trade_records: list[dict[str, Any]] = []
    skipped = 0
    skipped_by_year: dict[str, int] = {}

    def add_row(
        event: Event,
        session: str,
        rule: str,
        exit_index: int,
        entry: float,
        exit_price: float,
        exit_reason: str,
    ) -> None:
        year = candles[event.index].ts_utc.year
        pnl = (exit_price - entry) * event.direction - cost_points
        key = (event.concept, event.direction, session, rule, year)
        row = rows.setdefault(
            key,
            {
                "instrument": instrument,
                "timeframe": timeframe,
                "concept": event.concept,
                "direction": event.direction,
                "session": session,
                "exit_rule": rule,
                "year": year,
                "trades": 0,
                "wins": 0,
                "gross_profit": 0.0,
                "gross_loss": 0.0,
                "net": 0.0,
                "bars_held": 0,
                "exit_stop": 0,
                "exit_flip": 0,
                "exit_target": 0,
                "exit_time": 0,
                "exit_cap": 0,
            },
        )
        row["trades"] += 1
        row["wins"] += int(pnl > 0)
        row["gross_profit"] += max(0.0, pnl)
        row["gross_loss"] += min(0.0, pnl)
        row["net"] += pnl
        row["bars_held"] += exit_index - (event.index + 1) + 1
        row[f"exit_{exit_reason}"] += 1
        if include_trade_records:
            trade_records.append(
                {
                    "concept": event.concept,
                    "direction": event.direction,
                    "session": session,
                    "exit_rule": rule,
                    "entry_index": event.index + 1,
                    "exit_index": exit_index,
                    "exit_price": exit_price,
                    "exit_reason": exit_reason,
                }
            )

    for event in events:
        if event.index + 1 >= len(candles) or not _in_years(candles[event.index].ts_utc, years):
            continue
        session = _session(candles[event.index].ts_utc)
        if (
            eligible_keys is not None
            and (
                event.concept,
                event.direction,
                session,
            )
            not in eligible_keys
        ):
            continue
        if not event.concept.startswith("reject_") and not event.concept.startswith(
            "ema_vwap_eq_cross_"
        ):
            continue
        entry_index = event.index + 1
        entry = candles[entry_index].open
        level = event.level
        atr = atrs[event.index] if event.index < len(atrs) else None
        if level is None or atr in (None, 0):
            continue
        s1 = float(level)
        if (event.direction > 0 and s1 > entry) or (event.direction < 0 and s1 < entry):
            skipped += 1
            year = str(candles[event.index].ts_utc.year)
            skipped_by_year[year] = skipped_by_year.get(year, 0) + 1
            continue
        day_end = entry_index
        while (
            day_end + 1 < len(candles)
            and candles[day_end + 1].ts_utc.date() == candles[day_end].ts_utc.date()
        ):
            day_end += 1
        for horizon in (36, 108):
            horizon_bars = max(1, math.ceil(horizon / timeframe))
            end = min(day_end, entry_index + horizon_bars - 1)
            highs = [bar.high for bar in candles[entry_index : end + 1]]
            lows = [bar.low for bar in candles[entry_index : end + 1]]
            if event.direction > 0:
                mfe = (max(highs) - entry) / float(atr)
                mae = (entry - min(lows)) / float(atr)
            else:
                mfe = (entry - min(lows)) / float(atr)
                mae = (max(highs) - entry) / float(atr)
            excursions.setdefault(
                (
                    event.concept,
                    event.direction,
                    session,
                    horizon,
                    candles[event.index].ts_utc.year,
                ),
                [],
            ).append((mfe, mae))
        for rule in EXIT_RULES:
            stop = s1 if rule in {"S1", "target_1R", "target_2R"} else entry
            risk = abs(entry - s1)
            target = (
                entry + event.direction * risk * (1 if rule == "target_1R" else 2)
                if rule.startswith("target_")
                else None
            )
            if rule in {"S1", "S2"} and risk == 0 and rule == "S1":
                continue
            horizon_bars = None
            if rule.startswith("time_"):
                horizon_bars = max(1, math.ceil(int(rule.split("_")[1]) / timeframe))
            exit_index, exit_price, exit_reason = day_end, candles[day_end].close, "cap"
            for index in range(entry_index, day_end + 1):
                bar = candles[index]
                if rule in {"S1", "S2", "target_1R", "target_2R"} and (
                    rule != "S2" or index > entry_index
                ):
                    if event.direction > 0 and bar.low <= stop:
                        exit_index, exit_reason = index, "stop"
                        exit_price = bar.open if bar.open < stop else stop
                        break
                    if event.direction < 0 and bar.high >= stop:
                        exit_index, exit_reason = index, "stop"
                        exit_price = bar.open if bar.open > stop else stop
                        break
                if target is not None:
                    if (event.direction > 0 and bar.high >= target) or (
                        event.direction < 0 and bar.low <= target
                    ):
                        exit_index, exit_price, exit_reason = index, target, "target"
                        break
                # S1 and S2 are the owner's flip-or-stop rules.  The stop is
                # checked above (S2 is armed from the bar after entry), then a
                # same-bar flip may close the remaining position.
                if rule in {"flip", "S1", "S2"}:
                    line = _exit_line(event, index, ema9, vwap, avwap)
                    if line is not None:
                        if event.concept.startswith("ema_vwap_eq_cross_"):
                            flip = ema9[index] is not None and (
                                (ema9[index] - line <= 0)
                                if event.direction > 0
                                else (ema9[index] - line >= 0)
                            )
                        else:
                            flip = bar.close <= line if event.direction > 0 else bar.close >= line
                        if flip:
                            exit_index, exit_price, exit_reason = index, bar.close, "flip"
                            break
                if horizon_bars is not None and index >= entry_index + horizon_bars - 1:
                    exit_index, exit_price, exit_reason = index, bar.close, "time"
                    break
                if index == day_end:
                    exit_index, exit_price, exit_reason = index, bar.close, "cap"
                    break
            add_row(event, session, rule, exit_index, entry, exit_price, exit_reason)
    for row in rows.values():
        loss = abs(float(row["gross_loss"]))
        row["profit_factor"] = round(float(row["gross_profit"]) / loss, 4) if loss else None
        row["win_rate"] = round(int(row["wins"]) / int(row["trades"]), 4)
        row["avg_bars_held"] = round(int(row["bars_held"]) / int(row["trades"]), 3)
        for field in ("gross_profit", "gross_loss", "net"):
            row[f"{field}_raw"] = float(row[field])
            row[field] = round(float(row[field]), 4)
        del row["bars_held"]
    excursion_rows = []
    for (concept, direction, session, horizon, year), values in sorted(excursions.items()):
        mfes = sorted(v[0] for v in values)
        maes = sorted(v[1] for v in values)
        mid = len(values) // 2
        excursion_rows.append(
            {
                "direction": direction,
                "concept": concept,
                "session": session,
                "horizon_minutes": horizon,
                "year": year,
                "trades": len(values),
                "mfe_mean_atr": round(sum(mfes) / len(mfes), 4),
                "mfe_median_atr": round(mfes[mid], 4),
                "mfe_p90_atr": round(mfes[min(len(mfes) - 1, math.ceil(len(mfes) * 0.9) - 1)], 4),
                "mae_mean_atr": round(sum(maes) / len(maes), 4),
                "mae_median_atr": round(maes[mid], 4),
                "mae_p90_atr": round(maes[min(len(maes) - 1, math.ceil(len(maes) * 0.9) - 1)], 4),
            }
        )
    result = {
        "rows": sorted(
            rows.values(),
            key=lambda r: (
                r["concept"],
                r["direction"],
                r["session"],
                r["exit_rule"],
                r["year"],
            ),
        ),
        "excursions": excursion_rows,
        "s1_gap_skipped": skipped,
        "s1_gap_skipped_by_year": skipped_by_year,
    }
    if include_trade_records:
        result["trade_records"] = trade_records
    return result


def study_window(
    candles: Sequence[Candle],
    *,
    instrument: str,
    timeframe: int,
    cost_points: float,
    years: tuple[int, int],
    warmup_bars: int = WARMUP_BARS,
    check_window: bool = False,
    eligible_keys: set[tuple[str, int, str]] | None = None,
) -> dict[str, Any]:
    """Produce one deterministic JSON-ready study window."""
    window = split_window(candles, years, warmup_bars=warmup_bars)
    if not window:
        return {
            "instrument": instrument,
            "timeframe": timeframe,
            "cost_points": cost_points,
            "years": list(years),
            "candles": 0,
            "reactions": [],
            "event_catalog": [],
            "tested_definitions": 0,
            "owner_exit": [],
            "exit_study": {
                "rows": [],
                "excursions": [],
                "s1_gap_skipped": 0,
                "s1_gap_skipped_by_year": {},
            },
            "plain_trade": [],
            "s1_gap_skipped": 0,
            "s1_gap_skipped_by_year": {},
            "note": NO_VOLUME_NOTE,
        }
    all_events = t323_events(window)
    measured_events = [
        event for event in all_events if _in_years(window[event.index].ts_utc, years)
    ]
    catalog_counts: dict[tuple[str, int, str], int] = {}
    for event in measured_events:
        key = (event.concept, event.direction, _event_session(event, window))
        catalog_counts[key] = catalog_counts.get(key, 0) + 1
    tested_definitions = len(catalog_counts) * len(HORIZONS)
    reaction_rows = _study_reactions(
        window,
        instrument,
        cost_points=cost_points,
        years=years,
        min_events=1 if check_window else MIN_EVENTS,
    )
    if not check_window:
        for row in reaction_rows:
            row["verdict"] = reaction_verdict(row, tested_definitions)
    for row in reaction_rows:
        row["tested_at"] = datetime.now(UTC).isoformat()
        row["data_window"] = {"years": list(years), "warmup_bars": warmup_bars}
        row["minutes_after"] = row["horizon_bars"] * timeframe
    tested_at = datetime.now(UTC).isoformat()
    by_key: dict[tuple[str, int, str], list[str]] = {}
    for row in reaction_rows:
        by_key.setdefault((row["concept"], int(row["direction"]), row["session"]), []).append(
            str(row.get("verdict", "not_measured"))
        )
    event_catalog = [
        {
            "concept": concept,
            "direction": direction,
            "session": session,
            "events": count,
            "verdicts": sorted(set(by_key.get((concept, direction, session), ["not_measured"]))),
            "tested_at": tested_at,
            "data_window": {"years": list(years), "warmup_bars": warmup_bars},
        }
        for (concept, direction, session), count in sorted(catalog_counts.items())
    ]
    owner = _owner_exit_rows(
        window,
        [
            event
            for event in measured_events
            if event.concept.startswith("reject_")
            or event.concept in {"ema_vwap_eq_cross_up_9", "ema_vwap_eq_cross_down_9"}
        ],
        instrument=instrument,
        cost_points=cost_points,
        years=years,
    )
    if eligible_keys is None:
        eligible_keys = {
            (row["concept"], int(row["direction"]), row["session"])
            for row in reaction_rows
            if row.get("verdict") in {"survives", "tentative"}
        }
    exit_study = _exit_study(
        window,
        measured_events,
        instrument=instrument,
        timeframe=timeframe,
        cost_points=cost_points,
        years=years,
        eligible_keys=eligible_keys,
    )
    plain = plain_trade_table(
        window,
        instrument,
        events=measured_events,
        cost_points=cost_points,
        target_rs=(1.0, 2.0),
    )
    for row in plain:
        row["minutes_after"] = 36 * timeframe
    return {
        "instrument": instrument,
        "timeframe": timeframe,
        "cost_points": cost_points,
        "years": list(years),
        "candles": len(window),
        "events": len(measured_events),
        "event_catalog": event_catalog,
        "tested_definitions": tested_definitions,
        "reactions": reaction_rows,
        "owner_exit": owner["rows"],
        "exit_study": exit_study,
        "s1_gap_skipped": owner["s1_gap_skipped"],
        "s1_gap_skipped_by_year": owner["s1_gap_skipped_by_year"],
        "plain_trade": plain,
        "note": NO_VOLUME_NOTE,
    }


def _load_history(
    lake: Path,
    holdout: Path,
    config: Path,
    instrument: str,
    timeframe: int,
) -> tuple[Candle, ...]:
    from trader.lab.runner import holdout_months, load_histdata_candles

    sealed = holdout_months(holdout, (instrument,))
    if not sealed:
        # An empty set would load the sealed months as ordinary history.
        raise ValueError(f"no sealed holdout months for {instrument} under {holdout}")
    candles = load_histdata_candles(lake, instrument, timeframe, exclude_months=sealed)
    # T-323 explicitly loads every non-sealed candle in 2020-2025.  The lab's
    # generic training-year cap and 80% train split would silently drop 2024-25.
    return tuple(candles)


def run(args: argparse.Namespace) -> dict[str, Any]:
    instruments = tuple(item.strip() for item in args.instruments.split(",") if item.strip())
    timeframes = tuple(int(item) for item in parse_numbers(args.timeframes, cast=int))
    costs_override = (
        tuple(float(item) for item in parse_numbers(args.costs, cast=float)) if args.costs else None
    )
    splits = parse_year_splits(args.years)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"generated_at": datetime.now(UTC).isoformat(), "runs": []}
    for instrument in instruments:
        for timeframe in timeframes:
            candles = _load_history(
                Path(args.lake),
                Path(args.holdout),
                Path(args.config),
                instrument,
                timeframe,
            )
            # Keep only the studied years (plus warm-up) so the stated bar times are
            # the ones actually used.
            studied = (min(start for start, _ in splits), max(end for _, end in splits))
            candles = split_window(candles, studied, warmup_bars=args.warmup_bars)
            measured = [candle for candle in candles if _in_years(candle.ts_utc, studied)]
            train_years = splits[0]
            check_years = splits[1] if len(splits) > 1 else None
            run_rows: list[dict[str, Any]] = []
            costs = costs_for(instrument, costs_override)
            for cost in costs:
                train = study_window(
                    candles,
                    instrument=instrument,
                    timeframe=timeframe,
                    cost_points=cost,
                    years=train_years,
                    warmup_bars=args.warmup_bars,
                )
                eligible_keys = {
                    (row["concept"], int(row["direction"]), row["session"])
                    for row in train["reactions"]
                    if row.get("verdict") in {"survives", "tentative"}
                }
                check = (
                    study_window(
                        candles,
                        instrument=instrument,
                        timeframe=timeframe,
                        cost_points=cost,
                        years=check_years,
                        warmup_bars=args.warmup_bars,
                        check_window=True,
                        eligible_keys=eligible_keys,
                    )
                    if check_years
                    else None
                )
                train["check"] = check
                if check is not None:
                    check_by_key = {
                        (
                            row["concept"],
                            row["direction"],
                            row["horizon_bars"],
                            row["session"],
                        ): row
                        for row in check["reactions"]
                    }
                    for row in train["reactions"]:
                        key = (
                            row["concept"],
                            row["direction"],
                            row["horizon_bars"],
                            row["session"],
                        )
                        hold = check_by_key.get(key)
                        metrics = hold.get("year_metrics", {}) if hold else {}
                        row["check_year_metrics"] = metrics
                        row["holds_2024_2025"] = bool(
                            metrics.get("2024", {}).get("mean_atr", 0) > 0
                            and metrics.get("2025", {}).get("mean_atr", 0) > 0
                        )
                run_rows.append(train)
            payload = {
                "instrument": instrument,
                "timeframe": timeframe,
                "history_candles": len(measured),
                "note": NO_VOLUME_NOTE,
                "first_bar": measured[0].ts_utc.isoformat() if measured else None,
                "last_bar": measured[-1].ts_utc.isoformat() if measured else None,
                "runs": run_rows,
            }
            path = out_dir / f"{instrument}_{timeframe}m.json"
            path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
            summary["runs"].append(
                {
                    "instrument": instrument,
                    "timeframe": timeframe,
                    "path": str(path),
                    "history_candles": len(measured),
                }
            )
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    markdown = [
        "# T-323 read-only indicator study",
        "",
        NO_VOLUME_NOTE,
        "",
        "No deployment, gate, risk, spend, pause/kill, demo/live or broker setting was changed.",
        "",
    ]
    for item in summary["runs"]:
        markdown.append(
            f"- {item['instrument']} {item['timeframe']}m: `{item['path']}` "
            f"({item['history_candles']} history candles)"
        )
    (out_dir / "summary.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--config", default="config/strategy_lab.yaml")
    parser.add_argument("--out-dir", default="/workspace/state/discovery/t323")
    parser.add_argument("--instruments", default=",".join(DEFAULT_INSTRUMENTS))
    parser.add_argument("--timeframes", default=",".join(str(v) for v in DEFAULT_TIMEFRAMES))
    parser.add_argument(
        "--costs",
        default=None,
        help="override costs for every instrument; defaults are instrument-specific",
    )
    parser.add_argument("--years", default="2020-2023,2024-2025")
    parser.add_argument("--warmup-bars", type=int, default=WARMUP_BARS)
    args = parser.parse_args()
    if args.warmup_bars < 0:
        parser.error("--warmup-bars must be non-negative")
    result = run(args)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
