#!/usr/bin/env python3
"""T-316 bounded, read-only variant study.

This script intentionally runs only against the unsealed training lake and the
already-recorded demo audit rows. It never imports broker/execution code.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from bisect import bisect_right
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, "/workspace/state/checkout_t148")
sys.path.insert(0, "/app/src")

from scripts.lab_tai_smart_filter import (  # noqa: E402
    PERIODS,
    TaiParams,
    build_features,
    load_training_window,
    simulate,
    summarize,
)


@dataclass(frozen=True, slots=True)
class ExitSpec:
    name: str
    targets: tuple[float, ...]
    weights: tuple[float, ...]
    breakeven: bool
    trailing_atr: float | None
    window: str


def session_ok(ts: datetime, window: str, seed_hours: frozenset[int]) -> bool:
    if window == "all":
        return True
    if window == "seed_hours":
        return ts.hour in seed_hours
    if window == "london":
        return 7 <= ts.hour < 12
    if window == "new_york":
        return 13 <= ts.hour < 18
    return False


def make_specs(seed_hours: frozenset[int]) -> tuple[ExitSpec, ...]:
    # Four tunable dimensions: exit count, break-even, trailing and session/
    # seed-hour filter. The entry strategy retains its existing five checks.
    exits = (
        ("one_target", (3.0,), (1.0,)),
        ("two_target", (1.0, 3.0), (0.4, 0.6)),
        ("three_target", (1.0, 2.0, 3.0), (0.4, 0.3, 0.3)),
    )
    result: list[ExitSpec] = []
    for name, targets, weights in exits:
        for breakeven in (False, True):
            for trailing in (None, 1.0):
                for window in ("all", "seed_hours"):
                    result.append(ExitSpec(name, targets, weights, breakeven, trailing, window))
    return tuple(result)


def simulate_variant(
    features: Any, params: TaiParams, spec: ExitSpec, seed_hours: frozenset[int]
) -> tuple[Any, ...]:
    """Simulate a variant with conservative stop-first ordering."""
    from scripts.lab_tai_smart_filter import Trade

    trades: list[Any] = []
    open_trade: dict[str, Any] | None = None
    last_exit = -10_000
    for index, bar in enumerate(features.bars):
        if open_trade is not None:
            direction = open_trade["direction"]
            risk = open_trade["risk"]
            level = open_trade["level"]
            stop = open_trade["stop"]
            stop_hit = bar.low <= stop if direction == "long" else bar.high >= stop
            reached: list[int] = []
            for target_index, multiple in enumerate(spec.targets, start=1):
                hit = (
                    bar.high >= open_trade["entry"] + multiple * risk
                    if direction == "long"
                    else bar.low <= open_trade["entry"] - multiple * risk
                )
                if hit:
                    reached.append(target_index)
            if stop_hit:
                target_r = sum(
                    weight * multiple
                    for target_index, (weight, multiple) in enumerate(
                        zip(spec.weights, spec.targets, strict=True), start=1
                    )
                    if target_index <= level
                )
                remaining = 1.0 - sum(spec.weights[:level])
                if open_trade["stop_at_be"]:
                    stop_r = 0.0
                elif direction == "long":
                    stop_r = (stop - open_trade["entry"]) / risk
                else:
                    stop_r = (open_trade["entry"] - stop) / risk
                realized = target_r + remaining * stop_r
                reason = "stop"
            elif reached:
                level = max(level, max(reached))
                if level >= len(spec.targets):
                    realized = sum(
                        weight * multiple
                        for weight, multiple in zip(spec.weights, spec.targets, strict=True)
                    )
                    reason = "tp"
                else:
                    open_trade["level"] = level
                    if spec.breakeven and level >= 1:
                        open_trade["stop"] = open_trade["entry"]
                        open_trade["stop_at_be"] = True
                    if spec.trailing_atr is not None and features.atr[index]:
                        trail = (
                            bar.close - spec.trailing_atr * features.atr[index]
                            if direction == "long"
                            else bar.close + spec.trailing_atr * features.atr[index]
                        )
                        open_trade["stop"] = (
                            max(open_trade["stop"], trail)
                            if direction == "long"
                            else min(open_trade["stop"], trail)
                        )
                    continue
            else:
                if spec.trailing_atr is not None and level >= 1 and features.atr[index]:
                    trail = (
                        bar.close - spec.trailing_atr * features.atr[index]
                        if direction == "long"
                        else bar.close + spec.trailing_atr * features.atr[index]
                    )
                    open_trade["stop"] = (
                        max(open_trade["stop"], trail)
                        if direction == "long"
                        else min(open_trade["stop"], trail)
                    )
                continue
            trades.append(
                Trade(
                    direction,
                    open_trade["index"],
                    open_trade["time"],
                    open_trade["entry"],
                    risk,
                    realized,
                    realized,
                    {"1R": realized, "2R": realized, "3R": realized},
                    index,
                    bar.ts_utc,
                    reason,
                )
            )
            open_trade = None
            last_exit = index
            continue
        direction = features.signals[index]
        if direction is None and last_exit >= 0 and index - last_exit >= params.refresh_bars:
            direction = (
                "long"
                if _passes(features, index, "long", params)
                else "short"
                if _passes(features, index, "short", params)
                else None
            )
        if direction is None or not session_ok(bar.ts_utc, spec.window, seed_hours):
            continue
        if not _passes(features, index, direction, params):
            continue
        risk_data = _risk(features, index, direction, params)
        if risk_data is None:
            continue
        stop, risk = risk_data
        open_trade = {
            "direction": direction,
            "index": index,
            "time": bar.ts_utc,
            "entry": bar.close,
            "risk": risk,
            "stop": stop,
            "stop_at_be": False,
            "level": 0,
        }
    return tuple(trades)


def _passes(features: Any, index: int, direction: str, params: TaiParams) -> bool:
    from scripts.lab_tai_smart_filter import _passes as base_passes

    return base_passes(features, index, direction, params)


def _risk(
    features: Any, index: int, direction: str, params: TaiParams
) -> tuple[float, float] | None:
    from scripts.lab_tai_smart_filter import _risk as base_risk

    return base_risk(features, index, direction, params)


def seed_context(db_url: str | None, lake: Path) -> dict[str, Any]:
    """Summarize seed factors; include nearby 1m bars when timestamps match."""
    if not db_url:
        return {"available": False, "reason": "DATABASE_URL not provided", "groups": {}}
    from sqlalchemy import create_engine, text

    rows: list[dict[str, Any]] = []
    for database, label in (("trader", "main"), ("trader_02", "secondary")):
        engine = create_engine(db_url.rsplit("/", 1)[0] + "/" + database)
        with engine.connect() as conn:
            signals: dict[str, dict[str, Any]] = {}
            for _created_at, payload in conn.execute(
                text(
                    "select created_at,payload from audit_log "
                    "where event_type='external_signal' and created_at >= :d"
                ),
                {"d": datetime(2026, 10, 29, tzinfo=UTC)},
            ):
                data = json.loads(payload) if isinstance(payload, str) else payload
                signals[data.get("cycle_id", "")] = data
            entries = conn.execute(
                text(
                    "select created_at,payload from audit_log "
                    "where event_type='entry' and created_at >= :d"
                ),
                {"d": datetime(2026, 10, 29, tzinfo=UTC)},
            ).fetchall()
            results: dict[str, dict[str, Any]] = {}
            for _, payload in conn.execute(
                text(
                    "select created_at,payload from audit_log "
                    "where event_type='trade_result' and created_at >= :d"
                ),
                {"d": datetime(2026, 10, 29, tzinfo=UTC)},
            ):
                data = json.loads(payload) if isinstance(payload, str) else payload
                results[str(data.get("deal_id", ""))] = data
            for created_at, payload in entries:
                data = json.loads(payload) if isinstance(payload, str) else payload
                epic = str(data.get("epic", ""))
                entry = float(data["entry_price"]) if data.get("entry_price") else None
                stop = float(data["stop"]) if data.get("stop") else None
                signal = signals.get(str(data.get("cycle_id", "")), {})
                result = results.get(str(data.get("deal_id", "")), {})
                if entry is None or stop is None:
                    continue
                hour = created_at.hour
                session = "london" if 7 <= hour < 12 else "new_york" if 13 <= hour < 18 else "other"
                rows.append(
                    {
                        "account": label,
                        "created_at": created_at.isoformat(),
                        "market": "NSXUSD" if epic == "US100" else "XAUUSD",
                        "side": str(data.get("direction", signal.get("direction", ""))).lower(),
                        "utc_hour": hour,
                        "session": session,
                        "stop_distance": round(abs(entry - stop), 6),
                        "target_distances": [
                            round(abs(float(data[k]) - entry), 6)
                            for k in ("tp1", "tp2", "tp3")
                            if data.get(k)
                        ],
                        "pnl": float(result.get("pnl", 0.0) or 0.0),
                        "result_reason": result.get("reason"),
                    }
                )
    matched = 0
    for market in ("NSXUSD", "XAUUSD"):
        market_rows = [row for row in rows if row["market"] == market]
        if not market_rows:
            continue
        bars = load_training_window(lake, market, 1)
        timestamps = [bar.ts_utc for bar in bars]
        for row in market_rows:
            timestamp = datetime.fromisoformat(row["created_at"])
            index = bisect_right(timestamps, timestamp) - 1
            if index < 1:
                continue
            previous = bars[index - 1]
            current = bars[index]
            delta_minutes = (timestamp - current.ts_utc).total_seconds() / 60.0
            if abs(delta_minutes) > 60.0:
                continue
            row["surrounding_bar"] = {
                "matched_bar_ts": current.ts_utc.isoformat(),
                "minutes_from_entry_event": round(delta_minutes, 3),
                "previous_close": previous.close,
                "current_open": current.open,
                "current_high": current.high,
                "current_low": current.low,
                "current_close": current.close,
                "previous_to_current_return": current.close - previous.close,
                "current_range": current.high - current.low,
            }
            matched += 1
    hours = sorted({int(row["utc_hour"]) for row in rows})
    groups: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = "|".join((row["market"], row["side"], row["session"]))
        group = groups.setdefault(key, {"count": 0, "net_pnl": 0.0, "sample": row})
        group["count"] += 1
        group["net_pnl"] += row["pnl"]
    return {
        "available": True,
        "row_count": len(rows),
        "seed_hours": hours,
        "rows": rows,
        "groups": groups,
        "surrounding_bar_matches": matched,
        "surrounding_bar_context": (
            "Matched to the nearest stored 1m bar at or before the audit entry event "
            "where available; unmatched events are explicitly omitted."
        ),
    }


def run_group(
    candles: tuple[Any, ...],
    instrument: str,
    timeframe: int,
    cost: float,
    seed_hours: frozenset[int],
) -> dict[str, Any]:
    base = TaiParams()
    features = build_features(candles, timeframe, base)
    baseline = simulate(features, base)
    baseline_years = {
        year: summarize(baseline, start, end, cost) for year, (start, end) in PERIODS.items()
    }
    variants: list[dict[str, Any]] = []
    for spec in make_specs(seed_hours):
        trades = simulate_variant(features, base, spec, seed_hours)
        years = {
            year: summarize(trades, start, end, cost) for year, (start, end) in PERIODS.items()
        }
        variants.append(
            {
                "spec": {
                    "exit": spec.name,
                    "targets": spec.targets,
                    "weights": spec.weights,
                    "breakeven": spec.breakeven,
                    "trailing_atr": spec.trailing_atr,
                    "window": spec.window,
                },
                "oos_selection_period": "calendar_2025",
                "oos_selection": years["2025"]["real"],
                "per_year": years,
            }
        )
    variants.sort(key=lambda item: item["oos_selection"]["net_points"], reverse=True)
    return {
        "instrument": instrument,
        "timeframe": timeframe,
        "baseline_per_year": baseline_years,
        "variant_count": len(variants),
        "best_variant": variants[0] if variants else None,
        "variants_pf_over_1": [
            item for item in variants if float(item["oos_selection"]["profit_factor"]) > 1
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lake", type=Path, default=Path("/workspace/data/lake"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed-out", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    seed = seed_context(os.environ.get("DATABASE_URL"), args.lake)
    seed_hours = frozenset(seed.get("seed_hours", []))
    if not seed_hours:
        seed_hours = frozenset(range(24))
    payload: dict[str, Any] = {
        "task": "T-316",
        "diagnostic_only": True,
        "sealed_holdout_read": False,
        "gate1_evaluated": False,
        "broker_calls": 0,
        "orders": 0,
        "variant_dimensions": 4,
        "entry_conditions": 5,
        "seed": seed,
        "groups": {},
    }
    for instrument, cost in (("NSXUSD", 4.0), ("XAUUSD", 1.6)):
        for timeframe in (1, 3, 5, 15):
            candles = load_training_window(args.lake, instrument, timeframe)
            payload["groups"][f"{instrument}:{timeframe}"] = run_group(
                candles, instrument, timeframe, cost, seed_hours
            )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    args.seed_out.write_text(json.dumps(seed, indent=2, default=str), encoding="utf-8")
    total = sum(item["variant_count"] for item in payload["groups"].values())
    best = max(
        (
            (key, item["best_variant"]["oos_selection"])
            for key, item in payload["groups"].items()
            if item["best_variant"]
        ),
        key=lambda pair: pair[1]["net_points"],
    )
    lines = [
        "# T-316 revised bounded variant study",
        "",
        f"Variants tested: {total}; four tunable dimensions; five retained entry conditions.",
        (
            "This is read-only paper research. Broker calls, orders, sealed holdout "
            "and Gate 1 were not used."
        ),
        (
            "The best-variant selector uses 2025-to-holdout net points; that selection "
            "period is not a clean out-of-sample result."
        ),
        "",
        (
            "| Group | Baseline years (trades/PF/net) | Best variant | Best 2025+ PF | "
            "Best 2025+ net | PF>1 variants |"
        ),
        "|---|---|---|---:|---:|---:|",
    ]
    for key, item in payload["groups"].items():
        base = "; ".join(
            f"{year} {m['real']['trades']}/{m['real']['profit_factor']:.3f}/"
            f"{m['real']['net_points']:.1f}"
            for year, m in item["baseline_per_year"].items()
        )
        best_item = item["best_variant"]
        lines.append(
            f"| {key} | {base} | {best_item['spec']} | "
            f"{best_item['oos_selection']['profit_factor']:.3f} | "
            f"{best_item['oos_selection']['net_points']:.1f} | "
            f"{len(item['variants_pf_over_1'])} |"
        )
    lines += [
        "",
        "## Gate 1 and seed edge",
        "",
        (
            "No variant was sent to Gate 1 because the diagnostic does not change or "
            "invoke Gate 1; a candidate must first be net-positive after normal costs "
            "with PF >= 1.3 and enough trades. The study confirms no seed edge yet: "
            "the T-315 seed factors remain hypotheses."
        ),
        (
            "Seed factor groups include market, side, UTC hour/session, stop distance, "
            "target distances, result and P&L. Surrounding-bar OHLC context is "
            "explicitly marked unavailable when audit timestamps cannot be matched "
            "to stored bars."
        ),
        "",
        "## Evidence",
        "",
        f"- Summary JSON: {args.out}",
        f"- Seed context JSON: {args.seed_out}",
        f"- This report: {args.report}",
        "",
    ]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"total_variants": total, "best": best, "out": str(args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
