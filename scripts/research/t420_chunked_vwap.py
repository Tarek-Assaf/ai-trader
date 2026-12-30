# ruff: noqa: E501
"""T-420: bounded, resumable VWAP study over the raw minute lake.

Run in a separate low-priority research container.  It writes only state/discovery/t417
and checkpoints each year so interruption loses at most the current year.
"""

from __future__ import annotations

import json
from datetime import UTC
from pathlib import Path

import pyarrow.parquet as pq
from t417_vwap_validation import (
    BASE_COST,
    HOLDOUT_YEARS,
    SEED,
    TRAIN_YEARS,
    Signal,
    random_control,
    split_stats,
    trade_rows,
    walk_forward,
)

from trader.discovery.volume_study import Bar, Features, build_bars


def year_bars(hist_root: Path, volume_root: Path, year: int) -> list[Bar]:
    out: list[Bar] = []
    for hist_path in sorted((hist_root / str(year)).glob("*.parquet")):
        volume_path = volume_root / str(year) / hist_path.name
        if not volume_path.exists():
            continue
        hist_rows = pq.read_table(
            hist_path, columns=["ts_utc", "open", "high", "low", "close"]
        ).to_pylist()
        volume_rows = pq.read_table(volume_path, columns=["ts_utc", "volume"]).to_pylist()
        prices = {
            r["ts_utc"].astimezone(UTC): (r["open"], r["high"], r["low"], r["close"])
            for r in hist_rows
        }
        volumes = {r["ts_utc"].astimezone(UTC): float(r["volume"]) for r in volume_rows}
        out.extend(build_bars(prices, volumes, 15))
    return sorted(out, key=lambda b: b.start)


def replay(bars: list[Bar]) -> tuple[list[Signal], set[int]]:
    features = Features()
    signals: list[Signal] = []
    flips: set[int] = set()
    for index, bar in enumerate(bars):
        events = features.update(bar)
        if features.atr is not None:
            if ("ema9_vwap_cross_volume", -1) in events:
                signals.append(Signal(index, features.atr, bar.start.year, bar.start.isoformat()))
            if ("ema9_vwap_cross_volume", 1) in events:
                flips.add(index)
    return signals, flips


def main() -> None:
    root = Path("/workspace")
    hist_root = root / "data/lake/NSXUSD/1m"
    volume_root = root / "data/lake/alpaca/NSXUSD/1m"
    out = root / "state/discovery/t417"
    out.mkdir(parents=True, exist_ok=True)
    bars: list[Bar] = []
    # Resume from completed checkpoints. Replaying them is cheap and deterministic.
    for year in range(2019, 2026):
        cp = out / f"checkpoint_{year}.json"
        if not cp.exists():
            break
        payload = json.loads(cp.read_text())
        bars.extend(Bar(**row) for row in payload["bars"])
    start_year = (bars[-1].start.year + 1) if bars else 2019
    for year in range(start_year, 2026):
        current = year_bars(hist_root, volume_root, year)
        bars.extend(current)
        payload = {
            "year": year,
            "bar_count": len(current),
            "bars": [
                {
                    "start": b.start.isoformat(),
                    "open": b.open,
                    "high": b.high,
                    "low": b.low,
                    "close": b.close,
                    "volume": b.volume,
                }
                for b in current
            ],
        }
        tmp = out / f"checkpoint_{year}.json.tmp"
        tmp.write_text(json.dumps(payload, separators=(",", ":")))
        tmp.replace(out / f"checkpoint_{year}.json")
    bars = [b for b in bars if 2019 <= b.start.year <= 2025]
    signals, flips = replay(bars)
    variants = [
        "time_6",
        "stop_1.0atr",
        "stop_1.5atr",
        "stop_2.0atr",
        "flip_6",
        "tp_1R_stop_1.5atr",
        "tp_2R_stop_1.5atr",
        "be_after_1R_stop_1.5atr",
    ]
    results = {}
    for scale in (1.0, 1.5, 2.0):
        cost = BASE_COST * scale
        for variant in variants:
            rows = trade_rows(bars, signals, flips, variant, cost)
            results[f"{variant}|cost_x{scale:g}"] = {
                "cost_points": cost,
                "variant": variant,
                "cost_scale": scale,
                **split_stats(rows),
                "walk_forward_5fold": walk_forward(rows),
                "random_control_train": random_control(
                    bars,
                    len([r for r in rows if r["year"] in TRAIN_YEARS]),
                    flips,
                    variant,
                    cost,
                    years=TRAIN_YEARS,
                    seed=SEED,
                ),
                "random_control_holdout": random_control(
                    bars,
                    len([r for r in rows if r["year"] in HOLDOUT_YEARS]),
                    flips,
                    variant,
                    cost,
                    years=HOLDOUT_YEARS,
                    seed=SEED + 1,
                ),
            }
    report = {
        "task": "T-420/T-417",
        "research_only": True,
        "guest": "192.168.255.1",
        "hist_root": str(hist_root),
        "volume_root": str(volume_root),
        "bar_timeframe_minutes": 15,
        "horizon_bars": 6,
        "candidate": "ema9_vwap_cross_volume short",
        "bars": len(bars),
        "signals": len(signals),
        "train_years": sorted(TRAIN_YEARS),
        "holdout_years": sorted(HOLDOUT_YEARS),
        "multiple_testing_count": len(variants) * 3,
        "variants": variants,
        "results": results,
        "volume_feed_comparison": {
            "status": "blocked",
            "reason": "No retained IEX-only and SIP QQQ histories are present; only the prior proxy-study output is retained.",
            "prior_proxy": "/workspace/state/discovery/t337_verify_ema9_vwap.json",
        },
        "safety": {
            "broker_calls": 0,
            "orders": 0,
            "alerts": 0,
            "settings_changed": False,
            "gate_changed": False,
            "risk_changed": False,
            "pause_kill_changed": False,
            "demo_live_changed": False,
        },
    }
    (out / "t417_vwap_validation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    lines = [
        "# T-417 VWAP validation",
        "",
        f"Candidate: `{report['candidate']}` on retained 15m NSXUSD bars.",
        f"Bars: {len(bars):,}; signals: {len(signals):,}; multiple-testing family: {report['multiple_testing_count']}.",
        "",
        "Fixed candidate, next-bar-open short entries, non-overlapping trades, 6-bar horizon, conservative same-bar stop precedence. Costs are 4 price points scaled x1/x1.5/x2. Train is 2020-2023 and holdout is 2024-2025. Five chronological train folds and 100 matched random-entry controls are reported for every variant.",
        "",
        "| Variant/cost | Train trades | Train mean R | Holdout trades | Holdout mean R | Holdout PF | Holdout max DD R |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for key, value in results.items():
        tr, ho = value["train_2020_2023"], value["holdout_2024_2025"]
        lines.append(
            f"| {key} | {tr['trades']} | {tr['mean_r']} | {ho['trades']} | {ho['mean_r']} | {ho['profit_factor']} | {ho['max_drawdown_r']} |"
        )
    lines += [
        "",
        "Random controls use the same causal ATR risk denominator, cost scaling and exit rule as the signal rows. The JSON includes 100-repetition train and holdout distributions plus per-year control summaries for every variant.",
        "",
    ]
    for key, value in results.items():
        train_control = value["random_control_train"]
        holdout_control = value["random_control_holdout"]
        lines.append(
            f"- `{key}` controls: train mean R {train_control['mean_of_rep_means_r']}; "
            f"holdout mean R {holdout_control['mean_of_rep_means_r']}; "
            f"holdout per-year {holdout_control['per_year']}."
        )
    lines += [
        "",
        "IEX/SIP QQQ comparison is blocked because no retained IEX-only and SIP histories exist; no new provider/key/spend was used.",
        "",
        "Evidence JSON: `t417_vwap_validation.json`.",
    ]
    (out / "t417_vwap_validation.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
