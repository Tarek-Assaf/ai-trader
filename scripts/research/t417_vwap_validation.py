# ruff: noqa: E501
"""Read-only T-417 VWAP validation against the retained NSXUSD 15-minute cache.

This is deliberately a fixed-candidate study: it does not call a broker, place an
order, change a gate or touch the live/demo configuration.  The cache's volume is
the already-retained proxy used by T-337; the report explicitly refuses to claim
IEX-versus-SIP evidence when those feeds are not retained.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import UTC, timedelta
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

from trader.discovery.volume_study import Bar, Features, build_bars, session_label

HORIZON = 6
BASE_COST = 4.0
TRAIN_YEARS = set(range(2020, 2024))
HOLDOUT_YEARS = set(range(2024, 2026))
SEED = 417042


@dataclass(frozen=True)
class Signal:
    index: int
    atr: float
    year: int
    timestamp: str


def load_bars(hist_root: Path, volume_root: Path) -> list[Bar]:
    bars: list[Bar] = []
    for hist_path in sorted(hist_root.glob("*/*.parquet")):
        year = int(hist_path.parent.name)
        if year < 2019 or year > 2025:
            continue
        volume_path = volume_root / hist_path.parent.name / hist_path.name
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
        bars.extend(build_bars(prices, volumes, 15))
    return [bar for bar in bars if 2019 <= bar.start.year <= 2025]


def find_signals(bars: list[Bar]) -> tuple[list[Signal], set[int]]:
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


def walk_trade(
    bars: list[Bar],
    signal: Signal,
    flips: set[int],
    variant: str,
) -> tuple[float, str, int]:
    entry_index = signal.index + 1
    entry = bars[entry_index].open
    stop_mult = 1.5
    if variant == "stop_1.0atr":
        stop_mult = 1.0
    elif variant == "stop_2.0atr":
        stop_mult = 2.0
    risk = stop_mult * signal.atr
    stop = entry + risk
    target = None
    if variant == "tp_1R_stop_1.5atr":
        target = entry - risk
    elif variant == "tp_2R_stop_1.5atr":
        target = entry - 2 * risk
    breakeven = variant == "be_after_1R_stop_1.5atr"
    use_stop = variant != "time_6"
    last = min(entry_index + HORIZON, len(bars)) - 1
    for index in range(entry_index, last + 1):
        bar = bars[index]
        if breakeven and entry - bar.low >= risk:
            stop = entry
        # A same-bar stop is resolved first (conservative, deterministic).
        if use_stop and bar.high >= stop:
            return (
                max(stop, bar.open) if bar.open >= stop else stop,
                "stop",
                index - entry_index + 1,
            )
        if target is not None and bar.low <= target:
            return (
                min(target, bar.open) if bar.open <= target else target,
                "target",
                index - entry_index + 1,
            )
        if variant == "flip_6" and index > entry_index and index in flips:
            return bar.close, "flip", index - entry_index + 1
    return bars[last].close, "time", last - entry_index + 1


def trade_rows(
    bars: list[Bar], signals: list[Signal], flips: set[int], variant: str, cost: float
) -> list[dict]:
    rows: list[dict] = []
    busy_until = -1
    for signal in signals:
        entry_index = signal.index + 1
        if entry_index >= len(bars) or entry_index <= busy_until:
            continue
        if bars[entry_index].start - bars[signal.index].start != timedelta(minutes=15):
            continue
        exit_price, reason, held = walk_trade(bars, signal, flips, variant)
        entry = bars[entry_index].open
        stop_mult = (
            1.5
            if variant not in {"stop_1.0atr", "stop_2.0atr"}
            else float(variant.split("_")[1][0])
        )
        pnl_points = entry - exit_price - cost  # short candidate
        rows.append(
            {
                "signal": signal.timestamp,
                "year": signal.year,
                "entry": entry,
                "exit": exit_price,
                "exit_reason": reason,
                "bars_held": held,
                "pnl_points": pnl_points,
                "pnl_r": pnl_points / (signal.atr * stop_mult),
                "atr": signal.atr,
            }
        )
        busy_until = entry_index + held - 1
    return rows


def stats(rows: list[dict]) -> dict:
    if not rows:
        return {
            "trades": 0,
            "win_rate": None,
            "profit_factor": None,
            "mean_r": None,
            "max_drawdown_r": None,
            "worst_loss_streak": 0,
        }
    values = [r["pnl_r"] for r in rows]
    wins = [v for v in values if v > 0]
    losses = [-v for v in values if v <= 0]
    equity = peak = drawdown = 0.0
    streak = worst = 0
    for value in values:
        equity += value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
        if value <= 0:
            streak += 1
            worst = max(worst, streak)
        else:
            streak = 0
    return {
        "trades": len(rows),
        "win_rate": round(len(wins) / len(rows), 4),
        "profit_factor": round(sum(wins) / sum(losses), 4) if losses else None,
        "mean_r": round(mean(values), 6),
        "max_drawdown_r": round(drawdown, 6),
        "worst_loss_streak": worst,
        "net_r": round(sum(values), 6),
    }


def split_stats(rows: list[dict]) -> dict:
    return {
        "all": stats(rows),
        "train_2020_2023": stats([r for r in rows if r["year"] in TRAIN_YEARS]),
        "holdout_2024_2025": stats([r for r in rows if r["year"] in HOLDOUT_YEARS]),
        "per_year": {
            str(year): stats([r for r in rows if r["year"] == year])
            for year in sorted({r["year"] for r in rows})
        },
    }


def walk_forward(rows: list[dict]) -> list[dict]:
    train = sorted([r for r in rows if r["year"] in TRAIN_YEARS], key=lambda r: r["signal"])
    chunks = [train[i::5] for i in range(5)]
    return [
        {
            "fold": i + 1,
            "trades": len(chunk),
            "mean_r": round(mean([r["pnl_r"] for r in chunk]), 6) if chunk else None,
            "positive": bool(chunk and mean([r["pnl_r"] for r in chunk]) > 0),
        }
        for i, chunk in enumerate(chunks)
    ]


def atr_values(bars: list[Bar]) -> dict[int, float]:
    """Return the causal ATR used as the R denominator at each bar."""
    features = Features()
    values: dict[int, float] = {}
    for index, bar in enumerate(bars):
        features.update(bar)
        if features.atr is not None:
            values[index] = features.atr
    return values


def random_control(
    bars: list[Bar],
    count: int,
    flips: set[int],
    variant: str,
    cost: float,
    *,
    years: set[int] = TRAIN_YEARS,
    seed: int = SEED,
) -> dict:
    """Evaluate matched random entries with the signal path's ATR/R denominator."""
    atr_by_index = atr_values(bars)
    eligible = [
        i
        for i, bar in enumerate(bars[: -HORIZON - 1])
        if bar.start.year in years and session_label(bar.start) and i in atr_by_index
    ]
    rng = random.Random(seed)
    means = []
    per_year: dict[str, list[float]] = {str(year): [] for year in sorted(years)}
    for _ in range(100):
        picked = sorted(rng.sample(eligible, min(count, len(eligible))))
        signals = [
            Signal(i, atr_by_index[i], bars[i].start.year, bars[i].start.isoformat())
            for i in picked
        ]
        rows = trade_rows(bars, signals, flips, variant, cost)
        row_mean = stats(rows)["mean_r"]
        if row_mean is not None:
            means.append(row_mean)
        for year in per_year:
            year_mean = stats([r for r in rows if r["year"] == int(year)])["mean_r"]
            if year_mean is not None:
                per_year[year].append(year_mean)

    def distribution(items: list[float]) -> dict:
        return {
            "repetitions": len(items),
            "mean_of_rep_means_r": round(mean(items), 6) if items else None,
            "min_rep_mean_r": round(min(items), 6) if items else None,
            "max_rep_mean_r": round(max(items), 6) if items else None,
        }

    return {
        "repetitions": 100,
        "matched_signal_count": count,
        "eligible_count": len(eligible),
        **distribution(means),
        "per_year": {year: distribution(items) for year, items in per_year.items()},
    }


def main() -> None:
    hist_root = Path("/workspace/data/lake/NSXUSD/1m")
    volume_root = Path("/workspace/data/lake/alpaca/NSXUSD/1m")
    out = Path("/workspace/state/discovery/t417")
    out.mkdir(parents=True, exist_ok=True)
    bars = load_bars(hist_root, volume_root)
    signals, flips = find_signals(bars)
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
                    bars, len([r for r in rows if r["year"] in TRAIN_YEARS]), flips, variant, cost
                ),
            }
    report = {
        "task": "T-417",
        "research_only": True,
        "guest": "192.168.255.1",
        "hist_root": str(hist_root),
        "volume_root": str(volume_root),
        "cache_sha256": None,
        "bar_timeframe_minutes": 15,
        "horizon_bars": HORIZON,
        "candidate": "ema9_vwap_cross_volume short",
        "bars": len(bars),
        "signals": len(signals),
        "train_years": [2020, 2021, 2022, 2023],
        "holdout_years": [2024, 2025],
        "multiple_testing_count": len(variants) * 3,
        "variants": variants,
        "results": results,
        "volume_feed_comparison": {
            "status": "blocked",
            "reason": "No retained IEX-only and SIP QQQ history is present on the ESXi workspace; only the prior proxy-study outputs and NSXUSD cache are retained.",
            "searched": ["/workspace/data", "/workspace/state", "t337_verify_ema9_vwap.json"],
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
        "## Method",
        "",
        "Fixed candidate, next-bar-open short entries, non-overlapping trades, 6-bar horizon, conservative same-bar stop precedence. Costs are 4 price points scaled x1/x1.5/x2. Train is 2020-2023 and holdout is 2024-2025. Five chronological train folds and 100 matched random-entry control repetitions are reported for every variant. This is research-only; no broker or settings were touched.",
        "",
        "## Results",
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
        "## IEX/SIP volume",
        "",
        "Blocked: no retained IEX-only and SIP QQQ history is available on the ESXi workspace, so no overlap or result comparison is claimed. The prior proxy output is `t337_verify_ema9_vwap.json`; acquiring new provider data would require a separate owner-approved data decision.",
        "",
        "Evidence JSON: `t417_vwap_validation.json`.",
    ]
    (out / "t417_vwap_validation.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
