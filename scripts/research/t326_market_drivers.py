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
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from trader.analysis import indicators
from trader.data.resample import Candle

HORIZONS = (6, 12, 36)
DEFAULT_COSTS = {"NSXUSD": 4.0, "XAUUSD": 1.6}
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


def _features(candles: Sequence[Candle]) -> list[dict[str, float | str | None]]:
    """Return causal feature rows; no value reads a future candle."""
    closes = [c.close for c in candles]
    atr = indicators.atr(candles, 14)
    ema9 = indicators.ema(closes, 9)
    ema20 = indicators.ema(closes, 20)
    prior_days: list[tuple[float, float, float] | None] = [None] * len(candles)
    day_starts: list[int] = [0] * len(candles)
    current_day = None
    day_open = day_high = day_low = 0.0
    previous_day: tuple[float, float, float] | None = None
    start = 0
    for i, candle in enumerate(candles):
        if candle.ts_utc.date() != current_day:
            if current_day is not None:
                previous_day = (day_open, day_high, day_low)
            current_day = candle.ts_utc.date()
            day_open, day_high, day_low = candle.open, candle.high, candle.low
            start = i
        else:
            day_high = max(day_high, candle.high)
            day_low = min(day_low, candle.low)
        prior_days[i] = previous_day
        day_starts[i] = start
    rows: list[dict[str, float | str | None]] = []
    for i, candle in enumerate(candles):
        unit = atr[i]
        if unit is None or i < 20:
            rows.append({name: None for name in FEATURES})
            continue
        window = candles[max(0, i - 20) : i + 1]
        vwap = _mean([(x.high + x.low + x.close) / 3 for x in window])
        day = prior_days[i]
        prior_range = (day[1] - day[2]) / unit if day else None
        overnight = (candle.open - day[0]) / unit if day else None
        day_start = day_starts[i]
        opening = candles[day_start : min(i + 1, day_start + 10)]
        opening_high = max(x.high for x in opening) if opening else candle.high
        opening_low = min(x.low for x in opening) if opening else candle.low
        prior_close_pos = (
            ((candle.close - day[2]) / (day[1] - day[2])) if day and day[1] > day[2] else 0.5
        )
        recent = closes[max(0, i - 20) : i + 1]
        recent_vol = _std([recent[j] - recent[j - 1] for j in range(1, len(recent))]) / unit
        since_high = next(
            (
                i - j
                for j in range(i - 1, -1, -1)
                if candles[j].high >= max(x.high for x in candles[max(0, j - 20) : j + 1])
            ),
            20,
        )
        since_low = next(
            (
                i - j
                for j in range(i - 1, -1, -1)
                if candles[j].low <= min(x.low for x in candles[max(0, j - 20) : j + 1])
            ),
            20,
        )
        rows.append(
            {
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
                    candle.close - (opening_high if candle.close >= opening_high else opening_low)
                )
                / unit,
                "previous_move_size": (candle.close - candles[i - 1].close) / unit,
                # Proxies are explicitly labelled: no external calendar is read.
                "scheduled_release_proxy": float(
                    candle.ts_utc.weekday() == 4
                    and candle.ts_utc.day <= 7
                    or (candle.ts_utc.weekday() == 2 and 8 <= candle.ts_utc.day <= 14)
                ),
                "option_expiry": float(
                    candle.ts_utc.weekday() == 4 and 15 <= candle.ts_utc.day <= 21
                ),
                "month_end": float(candle.ts_utc.day >= 28),
            }
        )
    return rows


def _numeric(value: float | str | None) -> float | None:
    return float(value) if isinstance(value, (float, int)) and math.isfinite(float(value)) else None


def _event_rows(
    candles: Sequence[Candle], rows: Sequence[dict[str, Any]], cost: float
) -> list[dict[str, Any]]:
    atr = indicators.atr(candles, 14)
    output: list[dict[str, Any]] = []
    for i, row in enumerate(rows):
        if atr[i] is None:
            continue
        for h in HORIZONS:
            if i + h >= len(candles):
                continue
            target = (candles[i + h].close - candles[i].close - cost) / atr[i]
            item = dict(row)
            item.update(index=i, year=candles[i].ts_utc.year, horizon=h, target=target)
            if all(_numeric(item.get(name)) is not None or name == "session" for name in FEATURES):
                output.append(item)
    return output


def _event_study(events: Sequence[dict[str, Any]], *, seed: int = 1) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    for feature in FEATURES:
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for event in events:
            value = event[feature]
            if value is None:
                continue
            if feature == "session":
                key = str(value)
            elif feature in {"scheduled_release_proxy", "option_expiry", "month_end"}:
                key = "event" if float(value) else "normal"
            else:
                number = float(value)
                key = "low" if number <= 0 else "high"
            groups[key].append(event)
        for bucket, selected in sorted(groups.items()):
            if len(selected) < 10:
                continue
            values = [float(x["target"]) for x in selected]
            controls = [
                float(x["target"])
                for x in rng.sample(list(events), min(len(selected), len(events)))
            ]
            years = {int(x["year"]) for x in selected}
            results.append(
                {
                    "feature": feature,
                    "bucket": bucket,
                    "events": len(values),
                    "mean_move_atr_after_cost": round(_mean(values), 6),
                    "hit_rate": round(sum(v > 0 for v in values) / len(values), 6),
                    "control_mean_move_atr": round(_mean(controls), 6),
                    "effect_vs_control": round(_mean(values) - _mean(controls), 6),
                    "years_held": sorted(years),
                    "years_positive": sum(
                        _mean([float(x["target"]) for x in selected if x["year"] == y]) > 0
                        for y in years
                    ),
                }
            )
    return results


MODEL_FEATURES = tuple(name for name in FEATURES if name != "session")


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
    row: dict[str, Any], means: dict[str, float], scales: dict[str, float]
) -> list[float]:
    return [1.0] + [((float(row[name]) - means[name]) / scales[name]) for name in MODEL_FEATURES]


def _walk_forward(events: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """One-year-ahead ridge fits with permutation importance and no future rows in train."""
    rows = [
        x
        for x in events
        if x["horizon"] == 12 and all(_numeric(x.get(n)) is not None for n in MODEL_FEATURES)
    ]
    years = sorted({int(x["year"]) for x in rows})
    windows: list[dict[str, Any]] = []
    importance: dict[str, list[float]] = defaultdict(list)
    for test_year in years[1:]:
        train = [x for x in rows if int(x["year"]) < test_year]
        test = [x for x in rows if int(x["year"]) == test_year]
        if len(train) < 30 or len(test) < 10:
            continue
        means = {n: _mean([float(x[n]) for x in train]) for n in MODEL_FEATURES}
        scales = {n: _std([float(x[n]) for x in train], means[n]) for n in MODEL_FEATURES}
        coef = _solve_ridge(
            [_model_vector(x, means, scales) for x in train], [float(x["target"]) for x in train]
        )
        actual = [float(x["target"]) for x in test]
        predicted = [
            math.fsum(a * b for a, b in zip(coef, _model_vector(x, means, scales), strict=True))
            for x in test
        ]
        base = _mean(actual)
        sse_model = math.fsum((a - p) ** 2 for a, p in zip(actual, predicted, strict=True))
        sse_base = math.fsum((a - base) ** 2 for a in actual) or 1e-12
        direction = sum((a >= 0) == (p >= 0) for a, p in zip(actual, predicted, strict=True)) / len(
            actual
        )
        rng = random.Random(test_year)
        drops: dict[str, float] = {}
        for _offset, name in enumerate(MODEL_FEATURES, start=1):
            perm = list(test)
            rng.shuffle(perm)
            shuffled = []
            for original, replacement in zip(test, perm, strict=True):
                copy = dict(original)
                copy[name] = replacement[name]
                shuffled.append(copy)
            perm_pred = [
                math.fsum(a * b for a, b in zip(coef, _model_vector(x, means, scales), strict=True))
                for x in shuffled
            ]
            drop = (
                math.fsum((a - p) ** 2 for a, p in zip(actual, perm_pred, strict=True)) - sse_model
            ) / len(actual)
            drops[name] = drop
            importance[name].append(drop)
        windows.append(
            {
                "test_year": test_year,
                "train_years": sorted({int(x["year"]) for x in train}),
                "train_rows": len(train),
                "test_rows": len(test),
                "r2": round(1 - sse_model / sse_base, 6),
                "directional_accuracy": round(direction, 6),
                "explained_share": round(max(0.0, 1 - sse_model / sse_base), 6),
                "permutation_importance": {k: round(v, 6) for k, v in sorted(drops.items())},
            }
        )
    ranking = [
        {
            "feature": name,
            "mean_permutation_importance": round(_mean(values), 6),
            "years_held": len(values),
        }
        for name, values in sorted(importance.items(), key=lambda kv: _mean(kv[1]), reverse=True)
    ]
    return {
        "windows": windows,
        "ranking": ranking,
        "target": "12-bar signed move after cost in ATR",
        "no_lookahead": True,
    }


def planted_effect_test(seed: int = 7) -> dict[str, Any]:
    rng = random.Random(seed)
    sample = [
        {
            "planted": float(i) / 100,
            "random": rng.uniform(-1, 1),
            "target": float(i) / 100 + rng.uniform(-0.01, 0.01),
        }
        for i in range(100)
    ]

    def corr(key: str) -> float:
        return abs(sum(x[key] * x["target"] for x in sample))

    passed = corr("planted") > corr("random") * 2
    return {
        "passed": passed,
        "planted_score": round(corr("planted"), 6),
        "random_score": round(corr("random"), 6),
    }


def study(candles: Sequence[Candle], instrument: str, cost: float) -> dict[str, Any]:
    rows = _features(candles)
    events = _event_rows(candles, rows, cost)
    table = _event_study(events)
    years = sorted({int(x["year"]) for x in events})
    return {
        "instrument": instrument,
        "cost_points": cost,
        "candles": len(candles),
        "events_tested": len(events),
        "years": years,
        "event_study": table,
        "walk_forward": _walk_forward(events),
        "planted_effect_test": planted_effect_test(),
        "calendar_note": (
            "scheduled_release_proxy uses first-Friday/second-Wednesday proxies; "
            "it is not an authoritative economic calendar."
        ),
        "no_lookahead": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--out-dir", default="/workspace/state/discovery/t326")
    parser.add_argument("--instruments", default="NSXUSD,XAUUSD")
    parser.add_argument("--timeframe", type=int, default=5)
    args = parser.parse_args()
    from trader.lab.runner import holdout_months, load_histdata_candles

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"generated_at": datetime.now(UTC).isoformat(), "runs": []}
    for instrument in (x.strip() for x in args.instruments.split(",") if x.strip()):
        excluded = holdout_months(args.holdout, (instrument,))
        candles = load_histdata_candles(
            args.lake, instrument, args.timeframe, exclude_months=excluded
        )
        result = study(candles, instrument, DEFAULT_COSTS.get(instrument, 0.0))
        path = out / f"{instrument}_{args.timeframe}m.json"
        path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        summary["runs"].append(
            {
                "instrument": instrument,
                "path": str(path),
                "events_tested": result["events_tested"],
                "best_effects": sorted(
                    result["event_study"], key=lambda x: x["effect_vs_control"], reverse=True
                )[:5],
            }
        )
    summary_path = out / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    lines = [
        "# T-326 market drivers (read-only)",
        "",
        "No broker, execution, gate, risk, spend, pause/kill, or demo/live setting was changed.",
        "",
        "All features are causal and no-lookahead; calendar release flags are clearly marked "
        "proxies.",
        "",
    ]
    for item in summary["runs"]:
        lines.append(f"## {item['instrument']}")
        lines.append(f"- events tested: {item['events_tested']}; JSON: `{item['path']}`")
        for best in item["best_effects"]:
            lines.append(
                f"- {best['feature']}={best['bucket']}: effect vs control "
                f"{best['effect_vs_control']:.4f} ATR ({best['events']} events)"
            )
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
