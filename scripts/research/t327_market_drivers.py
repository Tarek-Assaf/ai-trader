"""T-327 read-only market-driver study with conservative FRED context.

This is a research-only wrapper around :mod:`t326_market_drivers`.  Daily FRED
observations are joined as-of with a publication lag; values are never used on
bars before that lag expires.  The command writes an evidence pack and never
imports execution, broker, gate, risk, or promotion code.
"""

from __future__ import annotations

import argparse
import bisect
import json
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]
from scripts.research import t326_market_drivers as base

from trader.data.resample import Candle

SERIES = (
    "NASDAQ100",
    "VIXCLS",
    "DGS2",
    "DGS10",
    "DTWEXBGS",
    "DCOILWTICO",
    "T10YIE",
    "DFF",
)
FEATURE_NAMES = tuple((*base.FEATURES, *(f"fred_{name}" for name in SERIES)))
DAILY_FEATURES = FEATURE_NAMES[len(base.FEATURES) :]


def _business_days_after(day: date, count: int) -> date:
    result = day
    remaining = count
    while remaining:
        result += timedelta(days=1)
        if result.weekday() < 5:
            remaining -= 1
    return result


def publication_date(observation_date: date, series_id: str) -> date:
    """Return the earliest UTC date on which an observation may be used."""
    if series_id == "DTWEXBGS":
        return observation_date + timedelta(days=8)
    return _business_days_after(observation_date, 2)


def _read_series(root: Path, series_id: str) -> list[tuple[date, float]]:
    path = root / f"{series_id}.parquet"
    if not path.exists():
        return []
    rows = pq.read_table(path, columns=["date", "value"]).to_pylist()
    result: list[tuple[date, float]] = []
    for row in rows:
        day = row["date"]
        value = row["value"]
        if isinstance(day, date) and value is not None:
            result.append((day, float(value)))
    return sorted(result)


def load_daily_series(
    root: Path, series_ids: Sequence[str] = SERIES
) -> dict[str, list[tuple[date, float]]]:
    """Load available daily FRED files without fetching or mutating data."""
    return {series_id: _read_series(root, series_id) for series_id in series_ids}


def _asof_values(
    candles: Sequence[Candle], series: dict[str, list[tuple[date, float]]]
) -> tuple[dict[str, list[float | None]], dict[str, int]]:
    columns: dict[str, list[float | None]] = {f"fred_{name}": [] for name in SERIES}
    usable: dict[str, int] = {name: 0 for name in SERIES}
    for series_id in SERIES:
        observations = series.get(series_id, [])
        available = [publication_date(day, series_id) for day, _ in observations]
        for candle in candles:
            index = bisect.bisect_right(available, candle.ts_utc.date()) - 1
            value = observations[index][1] if index >= 0 else None
            columns[f"fred_{series_id}"].append(value)
            if value is not None:
                usable[series_id] += 1
    return columns, usable


def _rows_with_daily(
    candles: Sequence[Candle], daily_root: Path
) -> tuple[base.FeatureColumns, dict[str, Any]]:
    rows = base._features(candles)
    series = load_daily_series(daily_root)
    extras, usable = _asof_values(candles, series)
    columns = dict(rows.columns)
    columns.update(extras)
    return base.FeatureColumns(columns, FEATURE_NAMES), {
        "feature_names": list(FEATURE_NAMES),
        "series": {
            name: {"rows": len(series[name]), "usable_candle_rows": usable[name]} for name in SERIES
        },
        "publication_lag": {
            "default": "two business days after observation date at 00:00 UTC",
            "DTWEXBGS": "eight calendar days after observation date at 00:00 UTC",
            "revision_note": (
                "FRED observations can be revised; this study uses the downloaded snapshot."
            ),
        },
    }


def _same_rows(
    candles: Sequence[Candle],
    rows: base.FeatureColumns,
    cost: float,
    timeframe: int,
    feature_names: Sequence[str],
    allowed: set[tuple[int, int]] | None = None,
) -> dict[str, Any]:
    horizons = base._horizons(timeframe)
    names = tuple(feature_names)
    events_by_horizon: dict[int, list[base.EventRow]] = {}
    for horizon in horizons:
        events = base._event_rows(candles, rows, cost, (horizon,), names)
        if allowed is not None:
            events = [event for event in events if (event.index, horizon) in allowed]
        events_by_horizon[horizon] = events
    table: list[dict[str, Any]] = []
    walk: dict[str, Any] = {}
    years = sorted({candle.ts_utc.year for candle in candles})
    training_years = set(years[:-1])
    for horizon, events in events_by_horizon.items():
        table.extend(base._event_study(events, training_years, feature_names=names))
        walk[str(horizon)] = base._walk_forward(events, (horizon,), names)["horizons"].get(
            str(horizon), {}
        )
    return {
        "events_tested": sum(len(events) for events in events_by_horizon.values()),
        "event_study": sorted(
            table, key=lambda row: abs(float(row["effect_vs_control"])), reverse=True
        ),
        "walk_forward": {"horizons": walk, "no_lookahead": True},
        "event_indices": {
            (event.index, event.horizon)
            for events in events_by_horizon.values()
            for event in events
        },
    }


def _jsonable(result: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in result.items() if key != "event_indices"}


def no_lookahead_daily_test(candles: Sequence[Candle], daily_root: Path) -> dict[str, Any]:
    if not candles:
        return {"passed": True, "rows": 0}
    series = load_daily_series(daily_root)
    before, _ = _asof_values(candles, series)
    changed = {name: list(values) for name, values in series.items()}
    for name, values in changed.items():
        if values:
            day, value = values[0]
            changed[name] = [(day, value + 999999.0), *values[1:]]
    after, _ = _asof_values(candles, changed)
    checks = []
    for i, candle in enumerate(candles):
        for name in DAILY_FEATURES:
            series_id = name.removeprefix("fred_")
            if (
                candle.ts_utc.date() < publication_date(changed[series_id][0][0], series_id)
                if changed[series_id]
                else False
            ):
                checks.append(before[name][i] == after[name][i])
    return {"passed": all(checks) if checks else True, "rows": len(candles), "checks": len(checks)}


def planted_daily_effect_test(seed: int = 11) -> dict[str, Any]:
    """Ensure the walk-forward model can find a daily driver, not a random one."""
    import random

    rng = random.Random(seed)
    names = ("fred_DFF", "random_daily")
    events: list[dict[str, Any]] = []
    for year in range(2018, 2025):
        for _ in range(60):
            driver = rng.uniform(-1.0, 1.0)
            random_value = rng.uniform(-1.0, 1.0)
            events.append(
                {
                    "year": year,
                    "horizon": 12,
                    "target": driver + rng.uniform(-0.01, 0.01),
                    "fred_DFF": driver,
                    "random_daily": random_value,
                }
            )
    result = base._walk_forward(events, (12,), names)["horizons"]["12"]
    ranking = {
        row["feature"]: row["mean_absolute_permutation_importance"] for row in result["ranking"]
    }
    planted = ranking.get("fred_DFF", 0.0)
    random_score = ranking.get("random_daily", 0.0)
    return {
        "passed": planted > random_score and bool(result["windows"]),
        "planted_score": round(planted, 6),
        "random_score": round(random_score, 6),
        "model_windows": len(result["windows"]),
    }


def study(
    candles: Sequence[Candle], instrument: str, cost: float, timeframe: int, daily_root: Path
) -> dict[str, Any]:
    rows, metadata = _rows_with_daily(candles, daily_root)
    context = _same_rows(candles, rows, cost, timeframe, FEATURE_NAMES)
    price = _same_rows(
        candles, base._features(candles), cost, timeframe, base.FEATURES, context["event_indices"]
    )
    return {
        "instrument": instrument,
        "cost_points": cost,
        "candles": len(candles),
        "price_only_same_rows": _jsonable(price),
        "price_plus_daily_context": _jsonable(context),
        "daily_metadata": metadata,
        "daily_no_lookahead_test": no_lookahead_daily_test(candles, daily_root),
        "planted_daily_effect_test": planted_daily_effect_test(),
        "holdout_years": {
            "2024": "reported in walk-forward windows",
            "2025": "reported in walk-forward windows",
        },
        "no_lookahead": True,
        "outside_data_note": (
            "Daily FRED values are research context only and may be revised; "
            "no strategy or runtime setting is changed."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--fred-root", default="/workspace/data/lake/fred")
    parser.add_argument("--out-dir", default="/workspace/state/discovery/t327_fred")
    parser.add_argument("--instruments", default="NSXUSD,XAUUSD")
    parser.add_argument("--timeframe", type=int, default=5)
    parser.add_argument("--max-years", type=int, default=None)
    args = parser.parse_args(argv)
    from trader.lab.runner import holdout_months, load_histdata_columns

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "runs": [],
        "safety": {"broker_calls": 0, "orders": 0, "settings_changed": False},
    }
    for instrument in (item.strip() for item in args.instruments.split(",") if item.strip()):
        excluded = holdout_months(args.holdout, (instrument,))
        series = load_histdata_columns(args.lake, instrument, 1, exclude_months=excluded)
        candles = base._select_years(series, args.timeframe, args.max_years)
        result = study(
            candles,
            instrument,
            base.DEFAULT_COSTS.get(instrument, 0.0),
            args.timeframe,
            Path(args.fred_root),
        )
        path = out / f"{instrument}_{args.timeframe}m.json"
        path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        summary["runs"].append(
            {
                "instrument": instrument,
                "path": str(path),
                "events_tested": result["price_plus_daily_context"]["events_tested"],
                "series": result["daily_metadata"]["series"],
            }
        )
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8"
    )
    lines = [
        "# T-327 market drivers with daily FRED context",
        "",
        (
            "Research-only; no broker, order, gate, risk, spend, pause/kill or "
            "demo/live setting changed."
        ),
        "",
        "Daily values are joined only after the conservative publication lag and may be revised.",
        "",
    ]
    for item in summary["runs"]:
        lines += [
            f"## {item['instrument']}",
            f"- JSON: `{item['path']}`",
            f"- events tested on the comparable rows: {item['events_tested']}",
            f"- features: {', '.join(FEATURE_NAMES)}",
            "- FRED row counts:",
        ]
        lines.extend(
            f"  - {name}: {meta['rows']} rows; {meta['usable_candle_rows']} usable candle rows"
            for name, meta in item["series"].items()
        )
        lines.append("")
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
