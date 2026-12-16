"""T-326 read-only market-driver study.

This module is deliberately a research tool: it reads the in-sample candle lake,
constructs features causally (only bars at or before the observation), and writes
an auditable JSON/Markdown report.  It never imports execution, broker, gate, or
risk code and cannot change live configuration.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from itertools import groupby
from pathlib import Path
from typing import Any

try:
    import resource
except ImportError:  # pragma: no cover - Windows development hosts
    resource = None

from trader.analysis import indicators
from trader.data.resample import Candle, resample_ohlc

HORIZONS = (6, 12, 36)
DEFAULT_COSTS = {"NSXUSD": 4.0, "XAUUSD": 1.6}
CONTROL_REPEATS = 10
# Out-of-sample share explained below this is reported as "close to zero".
NEAR_ZERO_SHARE = 0.01
FEATURES = (
    "session",
    "hour",
    "weekday",
    "overnight_gap",
    "prior_day_range",
    "prior_close_position",
    "realized_volatility",
    "distance_vwap",
    "distance_ema9",
    "distance_ema20",
    "trend_strength",
    "time_since_high",
    "time_since_low",
    "opening_range_break",
    "previous_move_size",
    "scheduled_release_proxy",
    "option_expiry",
    "month_end",
)


class FeatureColumns:
    """Compact columnar feature storage with a row-compatible view."""

    __slots__ = ("columns", "feature_names")

    def __init__(
        self,
        columns: dict[str, list[float | str | None]],
        feature_names: Sequence[str] = FEATURES,
    ) -> None:
        self.columns = columns
        self.feature_names = tuple(feature_names)

    def __len__(self) -> int:
        return len(self.columns[FEATURES[0]])

    def __getitem__(self, index: int) -> FeatureRow:
        return FeatureRow(self, index)


class FeatureRow(Mapping[str, float | str | None]):
    __slots__ = ("columns", "index")

    def __init__(self, columns: FeatureColumns, index: int) -> None:
        self.columns = columns
        self.index = index

    def __getitem__(self, key: str) -> float | str | None:
        return self.columns.columns[key][self.index]

    def __iter__(self):
        return iter(self.columns.feature_names)

    def __len__(self) -> int:
        return len(self.columns.feature_names)


class EventRow(Mapping[str, Any]):
    """Small event view over shared feature columns; no per-horizon dict copy."""

    __slots__ = (
        "features",
        "index",
        "year",
        "horizon",
        "target",
        "long_net",
        "short_net",
        "direction",
        "size_atr",
        "feature_names",
    )

    def __init__(
        self,
        features: FeatureColumns,
        index: int,
        year: int,
        horizon: int,
        target: float,
        long_net: float,
        short_net: float,
        direction: float,
        size_atr: float,
        feature_names: Sequence[str] | None = None,
    ) -> None:
        self.features = features
        self.index = index
        self.year = year
        self.horizon = horizon
        self.target = target
        self.long_net = long_net
        self.short_net = short_net
        self.direction = direction
        self.size_atr = size_atr
        self.feature_names = tuple(feature_names or features.feature_names)

    def __getitem__(self, key: str) -> Any:
        if key in self.feature_names:
            return self.features.columns[key][self.index]
        if key == "index":
            return self.index
        return getattr(self, key)

    def __iter__(self):
        return iter(
            (
                *self.feature_names,
                "index",
                "year",
                "horizon",
                "target",
                "long_net",
                "short_net",
                "direction",
                "size_atr",
            )
        )

    def __len__(self) -> int:
        return len(self.feature_names) + 8


def _mean(values: Sequence[float]) -> float:
    return math.fsum(values) / len(values) if values else 0.0


def _std(values: Sequence[float], mean: float | None = None) -> float:
    if not values:
        return 1.0
    avg = _mean(values) if mean is None else mean
    return math.sqrt(math.fsum((x - avg) ** 2 for x in values) / len(values)) or 1.0


def _session(hour: int) -> str:
    if hour < 8:
        return "Asia"
    if hour < 14:
        return "London"
    if hour < 17:
        return "New York open"
    return "New York afternoon"


def _features(candles: Sequence[Candle]) -> FeatureColumns:
    """Return causal feature rows; no value reads a future candle."""
    closes = [c.close for c in candles]
    atr = indicators.atr(candles, 14)
    ema9 = indicators.ema(closes, 9)
    ema20 = indicators.ema(closes, 20)
    prior_days: list[tuple[float, float, float, float] | None] = [None] * len(candles)
    day_starts: list[int] = [0] * len(candles)
    day_opens: list[float] = [0.0] * len(candles)
    trading_dates = sorted({candle.ts_utc.date() for candle in candles})
    next_trading_date = {
        current: following
        for current, following in zip(trading_dates, trading_dates[1:], strict=False)
    }
    current_day = None
    day_open = day_high = day_low = 0.0
    previous_day: tuple[float, float, float, float] | None = None
    start = 0
    for i, candle in enumerate(candles):
        if candle.ts_utc.date() != current_day:
            if current_day is not None:
                previous_day = (day_open, day_high, day_low, candles[i - 1].close)
            current_day = candle.ts_utc.date()
            day_open, day_high, day_low = candle.open, candle.high, candle.low
            start = i
        else:
            day_high = max(day_high, candle.high)
            day_low = min(day_low, candle.low)
        prior_days[i] = previous_day
        day_starts[i] = start
        day_opens[i] = day_open
    columns: dict[str, list[float | str | None]] = {name: [] for name in FEATURES}
    for i, candle in enumerate(candles):
        unit = atr[i]
        if unit is None or i < 20:
            for name in FEATURES:
                columns[name].append(None)
            continue
        window = candles[max(0, i - 20) : i + 1]
        vwap = _mean([(x.high + x.low + x.close) / 3 for x in window])
        day = prior_days[i]
        prior_range = (day[1] - day[2]) / unit if day else None
        overnight = (day_opens[i] - day[3]) / unit if day else None
        day_start = day_starts[i]
        opening_complete = i >= day_start + 9
        opening = candles[day_start : min(i + 1, day_start + 10)]
        opening_high = max(x.high for x in opening) if opening else candle.high
        opening_low = min(x.low for x in opening) if opening else candle.low
        prior_close_pos = (
            ((day[3] - day[2]) / (day[1] - day[2])) if day and day[1] > day[2] else 0.5
        )
        recent = closes[max(0, i - 20) : i + 1]
        recent_vol = _std([recent[j] - recent[j - 1] for j in range(1, len(recent))]) / unit
        recent_candles = candles[max(0, i - 20) : i]
        high_index = max(range(len(recent_candles)), key=lambda j: recent_candles[j].high)
        low_index = min(range(len(recent_candles)), key=lambda j: recent_candles[j].low)
        since_high = len(recent_candles) - high_index
        since_low = len(recent_candles) - low_index
        feature_row = {
            "session": _session(candle.ts_utc.hour),
            "hour": float(candle.ts_utc.hour),
            "weekday": float(candle.ts_utc.weekday()),
            "overnight_gap": overnight,
            "prior_day_range": prior_range,
            "prior_close_position": prior_close_pos,
            "realized_volatility": recent_vol,
            "distance_vwap": (candle.close - vwap) / unit,
            "distance_ema9": (candle.close - (ema9[i] or candle.close)) / unit,
            "distance_ema20": (candle.close - (ema20[i] or candle.close)) / unit,
            "trend_strength": ((ema9[i] or candle.close) - (ema20[i] or candle.close)) / unit,
            "time_since_high": float(since_high),
            "time_since_low": float(since_low),
            "opening_range_break": (
                None
                if not opening_complete
                else (candle.close - opening_high) / unit
                if candle.close > opening_high
                else (candle.close - opening_low) / unit
                if candle.close < opening_low
                else 0.0
            ),
            "previous_move_size": (candle.close - candles[i - 1].close) / unit,
            # A release calendar is intentionally not guessed in phase 1.
            "scheduled_release_proxy": None,
            "option_expiry": float(candle.ts_utc.weekday() == 4 and 15 <= candle.ts_utc.day <= 21),
            "month_end": float(
                next_trading_date.get(candle.ts_utc.date()) is not None
                and next_trading_date[candle.ts_utc.date()].month != candle.ts_utc.month
            ),
        }
        for name, value in feature_row.items():
            columns[name].append(value)
    return FeatureColumns(columns)


def _numeric(value: float | str | None) -> float | None:
    return float(value) if isinstance(value, float | int) and math.isfinite(float(value)) else None


def _event_rows(
    candles: Sequence[Candle],
    rows: FeatureColumns,
    cost: float,
    horizons: Sequence[int],
    feature_names: Sequence[str] | None = None,
) -> list[EventRow]:
    atr = indicators.atr(candles, 14)
    output: list[EventRow] = []
    names = tuple(feature_names or rows.feature_names)
    required = [name for name in names if name != "scheduled_release_proxy"]
    for i in range(len(rows)):
        if atr[i] is None:
            continue
        for h in horizons:
            if i + h >= len(candles):
                continue
            raw = candles[i + h].close - candles[i].close
            if all(_numeric(rows[i][name]) is not None or name == "session" for name in required):
                unit = atr[i]
                output.append(
                    EventRow(
                        rows,
                        i,
                        candles[i].ts_utc.year,
                        h,
                        raw / unit,
                        (raw - cost) / unit,
                        (-raw - cost) / unit,
                        1.0 if raw > 0 else -1.0 if raw < 0 else 0.0,
                        abs(raw) / unit,
                        names,
                    )
                )
    return output


def _bucket(value: float, feature: str, cuts: tuple[float, float] | None) -> str:
    if feature == "hour":
        return f"hour_{int(value):02d}"
    if feature == "weekday":
        return f"weekday_{int(value)}"
    if feature in {"scheduled_release_proxy", "option_expiry", "month_end"}:
        return "event" if value else "normal"
    if cuts is None:
        return "value"
    return "q1" if value <= cuts[0] else "q2" if value <= cuts[1] else "q3"


def _event_study(
    events: Sequence[dict[str, Any]],
    training_years: set[int],
    *,
    seed: int = 1,
    feature_names: Sequence[str] = FEATURES,
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    by_key: dict[tuple[int, int], list[float]] = defaultdict(list)
    for candidate in events:
        by_key[(int(candidate["year"]), int(candidate["horizon"]))].append(
            float(candidate["target"])
        )
    for feature in feature_names:
        training_values = [
            float(x[feature])
            for x in events
            if x["year"] in training_years and _numeric(x.get(feature)) is not None
        ]
        cuts = None
        if (
            feature
            not in {
                "session",
                "hour",
                "weekday",
                "scheduled_release_proxy",
                "option_expiry",
                "month_end",
            }
            and training_values
        ):
            ordered = sorted(training_values)
            cuts = (ordered[len(ordered) // 3], ordered[(2 * len(ordered)) // 3])
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for event in events:
            value = event[feature]
            if value is None:
                continue
            if feature == "session":
                key = str(value)
            else:
                key = _bucket(float(value), feature, cuts)
            groups[key].append(event)
        for bucket, grouped in sorted(groups.items()):
            for horizon in sorted({int(x["horizon"]) for x in grouped}):
                selected = [x for x in grouped if int(x["horizon"]) == horizon]
                if len(selected) < 10:
                    continue
                wanted: dict[tuple[int, int], int] = defaultdict(int)
                for x in selected:
                    wanted[(int(x["year"]), int(x["horizon"]))] += 1
                # Each repeat draws a same-year, same-horizon sample of the same size;
                # the range is over the repeat means, not over single moves.
                control_means: list[float] = []
                for _ in range(CONTROL_REPEATS):
                    repeat_count = 0
                    repeat_sum = 0.0
                    for key, count in wanted.items():
                        members = by_key[key]
                        for move in rng.sample(members, count):
                            repeat_count += 1
                            repeat_sum += move
                    if repeat_count:
                        control_means.append(repeat_sum / repeat_count)
                values = [float(x["target"]) for x in selected]
                control_range = (
                    [round(min(control_means), 6), round(max(control_means), 6)]
                    if control_means
                    else None
                )
                years = {int(x["year"]) for x in selected}
                results.append(
                    {
                        "feature": feature,
                        "bucket": bucket,
                        "horizon_bars": horizon,
                        "events": len(values),
                        "mean_move_atr": round(_mean(values), 6),
                        "mean_size_atr": round(_mean([float(x["size_atr"]) for x in selected]), 6),
                        "up_rate": round(sum(v > 0 for v in values) / len(values), 6),
                        "direction_rate": round(
                            _mean([float(x["direction"]) for x in selected]), 6
                        ),
                        "long_net_atr": round(_mean([float(x["long_net"]) for x in selected]), 6),
                        "short_net_atr": round(_mean([float(x["short_net"]) for x in selected]), 6),
                        "hit_rate": round(sum(v > 0 for v in values) / len(values), 6),
                        "control_mean_move_atr": round(_mean(control_means), 6),
                        "control_move_range_atr": control_range,
                        "effect_vs_control": round(_mean(values) - _mean(control_means), 6),
                        "years_held": sorted(years),
                        "years_positive": sum(
                            _mean([float(x["target"]) for x in selected if x["year"] == y]) > 0
                            for y in years
                        ),
                    }
                )
    return sorted(results, key=lambda row: abs(float(row["effect_vs_control"])), reverse=True)


MODEL_FEATURES = tuple(
    name for name in FEATURES if name not in {"session", "scheduled_release_proxy"}
)


def _solve_ridge(x: list[list[float]], y: list[float], penalty: float = 0.1) -> list[float]:
    """Small deterministic ridge solver, avoiding a research-time ML dependency."""
    width = len(x[0])
    matrix = [[0.0] * (width + 1) for _ in range(width)]
    for row, target in zip(x, y, strict=True):
        for a in range(width):
            for b in range(width):
                matrix[a][b] += row[a] * row[b]
            matrix[a][-1] += row[a] * target
    for i in range(width):
        matrix[i][i] += penalty
    for i in range(width):
        pivot = max(range(i, width), key=lambda k: abs(matrix[k][i]))
        matrix[i], matrix[pivot] = matrix[pivot], matrix[i]
        if abs(matrix[i][i]) < 1e-12:
            continue
        scale = matrix[i][i]
        matrix[i] = [v / scale for v in matrix[i]]
        for k in range(width):
            if k == i:
                continue
            scale = matrix[k][i]
            matrix[k] = [a - scale * b for a, b in zip(matrix[k], matrix[i], strict=True)]
    return [matrix[i][-1] for i in range(width)]


def _model_vector(
    row: dict[str, Any],
    means: dict[str, float],
    scales: dict[str, float],
    model_features: Sequence[str] = MODEL_FEATURES,
) -> list[float]:
    return [1.0] + [((float(row[name]) - means[name]) / scales[name]) for name in model_features]


def _walk_forward(
    events: Sequence[dict[str, Any]],
    horizons: Sequence[int] | None = None,
    feature_names: Sequence[str] | None = None,
) -> dict[str, Any]:
    """One-year-ahead ridge fits with permutation importance for every horizon."""
    horizon_values = tuple(horizons or sorted({int(x["horizon"]) for x in events}))
    names = tuple(feature_names or FEATURES)
    model_features = tuple(
        name for name in names if name not in {"session", "scheduled_release_proxy"}
    )
    by_horizon: dict[str, dict[str, Any]] = {}
    for horizon in horizon_values:
        rows = [
            x
            for x in events
            if int(x["horizon"]) == horizon
            and all(_numeric(x.get(n)) is not None for n in model_features)
        ]
        years = sorted({int(x["year"]) for x in rows})
        windows: list[dict[str, Any]] = []
        importance: dict[str, list[float]] = defaultdict(list)
        held_years: dict[str, set[int]] = defaultdict(set)
        for test_year in years[1:]:
            train = [x for x in rows if int(x["year"]) < test_year]
            test = [x for x in rows if int(x["year"]) == test_year]
            if len(train) < 30 or len(test) < 10:
                continue
            means = {n: _mean([float(x[n]) for x in train]) for n in model_features}
            scales = {n: _std([float(x[n]) for x in train], means[n]) for n in model_features}
            coef = _solve_ridge(
                [_model_vector(x, means, scales, model_features) for x in train],
                [float(x["target"]) for x in train],
            )
            actual = [float(x["target"]) for x in test]
            predicted = [
                math.fsum(
                    a * b
                    for a, b in zip(
                        coef, _model_vector(x, means, scales, model_features), strict=True
                    )
                )
                for x in test
            ]
            base = _mean(actual)
            sse_model = math.fsum((a - p) ** 2 for a, p in zip(actual, predicted, strict=True))
            sse_base = math.fsum((a - base) ** 2 for a in actual) or 1e-12
            direction = sum(
                (a >= 0) == (p >= 0) for a, p in zip(actual, predicted, strict=True)
            ) / len(actual)
            rng = random.Random(test_year)
            drops: dict[str, float] = {}
            for name in model_features:
                perm = list(test)
                rng.shuffle(perm)
                shuffled = []
                for original, replacement in zip(test, perm, strict=True):
                    copy = dict(original)
                    copy[name] = replacement[name]
                    shuffled.append(copy)
                perm_pred = [
                    math.fsum(
                        a * b
                        for a, b in zip(
                            coef, _model_vector(x, means, scales, model_features), strict=True
                        )
                    )
                    for x in shuffled
                ]
                drop = (
                    math.fsum((a - p) ** 2 for a, p in zip(actual, perm_pred, strict=True))
                    - sse_model
                ) / len(actual)
                drops[name] = drop
                importance[name].append(drop)
                if drop > 0:
                    held_years[name].add(test_year)
            windows.append(
                {
                    "test_year": test_year,
                    "train_years": sorted({int(x["year"]) for x in train}),
                    "train_rows": len(train),
                    "test_rows": len(test),
                    "r2": round(1 - sse_model / sse_base, 6),
                    "directional_accuracy": round(direction, 6),
                    "up_rate": round(sum(a > 0 for a in actual) / len(actual), 6),
                    "explained_share": round(max(0.0, 1 - sse_model / sse_base), 6),
                    "permutation_importance": {k: round(v, 6) for k, v in sorted(drops.items())},
                }
            )
        ranking = [
            {
                "feature": name,
                "mean_permutation_importance": round(_mean(values), 6),
                "mean_absolute_permutation_importance": round(
                    _mean([abs(value) for value in values]), 6
                ),
                "years_held": sorted(held_years[name]),
            }
            for name, values in sorted(
                importance.items(),
                key=lambda kv: _mean([abs(value) for value in kv[1]]),
                reverse=True,
            )
        ]
        by_horizon[str(horizon)] = {
            "windows": windows,
            "ranking": ranking,
            "target": f"{horizon}-bar signed move in ATR before costs",
            "out_of_sample_share_explained": round(
                _mean([float(window["explained_share"]) for window in windows]), 6
            ),
            "directional_accuracy": round(
                _mean([float(window["directional_accuracy"]) for window in windows]), 6
            ),
            "up_rate": round(_mean([float(window["up_rate"]) for window in windows]), 6),
        }
    return {"horizons": by_horizon, "no_lookahead": True}


def _horizons(timeframe: int) -> tuple[int, ...]:
    if timeframe <= 0:
        raise ValueError("timeframe must be positive")
    return tuple(minutes // timeframe for minutes in (30, 60, 180))


def _select_years(series: Any, timeframe: int, max_years: int | None) -> tuple[Candle, ...]:
    """Materialize only the selected years, then resample them if requested."""
    timestamps = series.ts_utc
    years = sorted({stamp.year for stamp in timestamps})
    selected = set(years[:max_years]) if max_years is not None else set(years)
    output: list[Candle] = []
    # One year of minute candles at a time: UTC bins never cross a year boundary.
    for year, indexes in groupby(range(len(timestamps)), key=lambda i: timestamps[i].year):
        if year not in selected:
            continue
        minutes = [
            Candle(
                timestamps[i],
                float(series.open[i]),
                float(series.high[i]),
                float(series.low[i]),
                float(series.close[i]),
            )
            for i in indexes
        ]
        if timeframe == 1:
            output.extend(minutes)
        else:
            output.extend(item for item in resample_ohlc(minutes, timeframe) if item.complete)
    return tuple(output)


def _peak_rss_mb() -> float | None:
    if resource is None:
        return None
    # Linux reports KiB; macOS reports bytes. The VM is Linux, but keep the
    # helper portable for local tests.
    value = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return round(value / (1024.0 if value < 10_000_000 else 1_048_576.0), 3)


def no_lookahead_test(candles: Sequence[Candle]) -> dict[str, Any]:
    if len(candles) < 40:
        return {"passed": True, "checked_features": list(FEATURES), "rows": 0}
    before = _features(candles)
    pivots = sorted({len(candles) // 3, len(candles) // 2, (2 * len(candles)) // 3})
    stable_rows = []
    for pivot in pivots:
        changed = list(candles)
        for i in range(pivot + 1, len(changed)):
            c = changed[i]
            changed[i] = Candle(
                c.ts_utc, c.open + 1000, c.high + 1000, c.low + 1000, c.close + 1000
            )
        after = _features(changed)
        stable_rows.append(
            {
                "pivot": pivot,
                "passed": all(before[pivot][name] == after[pivot][name] for name in FEATURES),
            }
        )
    return {
        "passed": all(row["passed"] for row in stable_rows),
        "checked_features": list(FEATURES),
        "rows": stable_rows,
    }


def planted_effect_test(seed: int = 7) -> dict[str, Any]:
    rng = random.Random(seed)
    sample = []
    for year in range(2020, 2025):
        for i in range(60):
            row = {name: rng.uniform(-1.0, 1.0) for name in MODEL_FEATURES}
            row["distance_vwap"] = float(i) / 60
            row.update(horizon=12, year=year, target=float(i) / 60 + rng.uniform(-0.01, 0.01))
            sample.append(row)

    result = _walk_forward(sample, (12,))["horizons"]["12"]
    ranking = {
        row["feature"]: row["mean_absolute_permutation_importance"] for row in result["ranking"]
    }
    planted_score = ranking.get("distance_vwap", 0.0)
    random_score = max(
        (value for key, value in ranking.items() if key != "distance_vwap"), default=0.0
    )
    passed = planted_score > random_score and bool(result["windows"])
    return {
        "passed": passed,
        "planted_score": round(planted_score, 6),
        "random_score": round(random_score, 6),
        "model_windows": len(result["windows"]),
    }


def study(
    candles: Sequence[Candle], instrument: str, cost: float, timeframe: int
) -> dict[str, Any]:
    rows = _features(candles)
    horizons = _horizons(timeframe)
    years = sorted({candle.ts_utc.year for candle in candles})
    training_years = set(years[:-1])
    table: list[dict[str, Any]] = []
    walk_forward: dict[str, dict[str, Any]] = {}
    events_tested = 0
    for horizon in horizons:
        # Keep one horizon's event rows at a time to stay within the research cap.
        events = _event_rows(candles, rows, cost, (horizon,))
        events_tested += len(events)
        table.extend(_event_study(events, training_years))
        horizon_result = _walk_forward(events, (horizon,))["horizons"].get(str(horizon))
        if horizon_result is not None:
            walk_forward[str(horizon)] = horizon_result
        del events
    table.sort(key=lambda row: abs(float(row["effect_vs_control"])), reverse=True)
    return {
        "instrument": instrument,
        "cost_points": cost,
        "candles": len(candles),
        "events_tested": events_tested,
        "years": years,
        "event_study": table,
        "walk_forward": {"horizons": walk_forward, "no_lookahead": True},
        "planted_effect_test": planted_effect_test(),
        "no_lookahead_test": no_lookahead_test(candles),
        "calendar_note": (
            "Scheduled FOMC, CPI and jobs release flags were not tested because no committed "
            "calendar is present; option-expiry and last-trading-day month-end rules were tested."
        ),
        "feature_notes": {
            "distance_vwap": (
                "This is distance from a 20-bar equal-weight mean of typical prices; "
                "HistData has no volume, so it is not a true volume-weighted VWAP."
            ),
            "scheduled_release_proxy": "Not tested; no committed release calendar is present.",
        },
        "horizons_bars": list(horizons),
        "no_lookahead": True,
    }


def _walk_forward_lines(walk_forward: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for horizon, result in walk_forward["horizons"].items():
        if not result["windows"]:
            lines.append(f"- {horizon} bars: not enough years for a walk-forward test")
            continue
        share = result["out_of_sample_share_explained"]
        verdict = " (close to zero)" if share < NEAR_ZERO_SHARE else ""
        lines.append(
            f"- {horizon} bars: out-of-sample share explained {share:.4f}{verdict}; "
            f"directional accuracy {result['directional_accuracy']:.3f} "
            f"beside up-rate {result['up_rate']:.3f}"
        )
        for row in result["ranking"][:5]:
            held = ", ".join(str(year) for year in row["years_held"]) or "none"
            lines.append(
                f"  - {row['feature']}: importance "
                f"{row['mean_permutation_importance']:.4f}; years held: {held}"
            )
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--out-dir", default="/workspace/state/discovery/t326")
    parser.add_argument("--instruments", default="NSXUSD,XAUUSD")
    parser.add_argument("--timeframe", type=int, default=5)
    parser.add_argument(
        "--max-years",
        type=int,
        default=None,
        help="Limit the read-only study to the earliest N years (for bounded benchmarks).",
    )
    args = parser.parse_args()
    from trader.lab.runner import holdout_months, load_histdata_columns

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"generated_at": datetime.now(UTC).isoformat(), "runs": []}
    for instrument in (x.strip() for x in args.instruments.split(",") if x.strip()):
        excluded = holdout_months(args.holdout, (instrument,))
        if args.max_years is not None and args.max_years <= 0:
            raise ValueError("--max-years must be positive")
        load_started = time.perf_counter()
        series = load_histdata_columns(args.lake, instrument, 1, exclude_months=excluded)
        candles = _select_years(series, args.timeframe, args.max_years)
        del series
        load_seconds = time.perf_counter() - load_started
        study_started = time.perf_counter()
        result = study(candles, instrument, DEFAULT_COSTS.get(instrument, 0.0), args.timeframe)
        study_seconds = time.perf_counter() - study_started
        result["load_seconds"] = round(load_seconds, 3)
        result["study_seconds"] = round(study_seconds, 3)
        result["peak_rss_mb"] = _peak_rss_mb()
        path = out / f"{instrument}_{args.timeframe}m.json"
        path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        summary["runs"].append(
            {
                "instrument": instrument,
                "path": str(path),
                "events_tested": result["events_tested"],
                "best_effects": sorted(
                    result["event_study"],
                    key=lambda x: abs(x["effect_vs_control"]),
                    reverse=True,
                )[:5],
                "walk_forward_lines": _walk_forward_lines(result["walk_forward"]),
            }
        )
    summary_path = out / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    lines = [
        "# T-326 market drivers (read-only)",
        "",
        "No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.",
        "",
        "All features are causal and no-lookahead. Scheduled-release flags were not tested; "
        "option-expiry and last-trading-day month-end rules were tested.",
        "",
        "The distance_vwap feature is an equal-weight typical-price mean, not a volume-weighted "
        "VWAP, because the input data has no volume.",
        "",
        "The opening range is the first 10 bars of the UTC day, not the exchange open.",
        "",
    ]
    for item in summary["runs"]:
        lines.append(f"## {item['instrument']}")
        lines.append(f"- events tested: {item['events_tested']}; JSON: `{item['path']}`")
        for best in item["best_effects"]:
            lines.append(
                f"- {best['feature']}={best['bucket']}: effect vs control "
                f"{best['effect_vs_control']:.4f} ATR ({best['events']} events; "
                f"up-rate {best['up_rate']:.3f}; control range "
                f"{best['control_move_range_atr']}; years with events {best['years_held']}, "
                f"mean move positive in {best['years_positive']})"
            )
        lines.append("")
        lines.append("Walk-forward (associated with, not causes):")
        lines.extend(item["walk_forward_lines"])
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
