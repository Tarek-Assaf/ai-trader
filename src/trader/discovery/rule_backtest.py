"""Trade-by-trade backtest of the EMA9 x VWAP volume rule, on the index or on QQQ itself.

Research only: no broker, no order, no setting.  The rule comes from T-337 (EMA9 crosses
VWAP while relative volume is high).  Entry is the next bar's open, one trade at a time,
with exits compared side by side: time (36 bars), a fixed ATR stop with the same time cap,
and a flip (the cross reverses) with the same cap.  Every trade keeps the context known at
the signal bar so winners and losers can be compared.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import UTC
from pathlib import Path
from statistics import mean
from typing import Any

from trader.discovery.volume_study import Bar, Features, build_bars, read_minutes, session_label

HORIZON_BARS = 36
STOP_MULTIPLES = (1.0, 1.5, 2.0)
COSTS = {"NSXUSD": (4.0, 6.0), "QQQ": (0.02, 0.04), "XAUUSD": (1.6, 2.4)}
SELECTION_YEARS = range(2020, 2024)
HOLDOUT_YEARS = range(2024, 2026)
TARGET = "ema9_vwap_cross_volume"


@dataclass(frozen=True, slots=True)
class Trade:
    exit_rule: str
    side: int
    signal_time: str
    entry: float
    exit: float
    exit_reason: str
    bars_held: int
    pnl_points: float
    pnl_atr: float
    atr: float
    relvol: float | None
    vwap_gap_atr: float | None
    ema_gap_atr: float | None
    hour_ny: int
    year: int


def run_trade(
    bars: list[Bar],
    entry_index: int,
    side: int,
    atr: float,
    rule: str,
    stop_multiple: float,
    flip_at: set[int],
) -> tuple[float, str, int]:
    """Walk forward from the entry bar; return (exit price, reason, bars held).  Stop wins ties."""
    entry = bars[entry_index].open
    stop = entry - side * stop_multiple * atr if rule.startswith("stop") else None
    last = min(entry_index + HORIZON_BARS, len(bars)) - 1
    for index in range(entry_index, last + 1):
        bar = bars[index]
        if stop is not None:
            if side < 0 and bar.high >= stop:
                return (
                    max(stop, bar.open) if bar.open >= stop else stop,
                    "stop",
                    index - entry_index + 1,
                )
            if side > 0 and bar.low <= stop:
                return (
                    min(stop, bar.open) if bar.open <= stop else stop,
                    "stop",
                    index - entry_index + 1,
                )
        if rule == "flip" and index in flip_at and index > entry_index:
            return bar.close, "flip", index - entry_index + 1
    return bars[last].close, "time", last - entry_index + 1


def simulate(bars: list[Bar], cost: float, side: int = -1) -> dict[str, list[Trade]]:
    """Run the signal once, then every exit rule on the same entries (non-overlapping per rule)."""
    features = Features()
    signals: list[tuple[int, float, dict[str, float | None]]] = []
    flips: set[int] = set()
    for index, bar in enumerate(bars):
        events = features.update(bar)
        names = {(n, s) for n, s in events}
        if (TARGET, side) in names and features.atr:
            signals.append((index, features.atr, dict(features.context)))
        if (TARGET, -side) in names:
            flips.add(index)
    results: dict[str, list[Trade]] = {}
    rules = [("time", 0.0)] + [(f"stop_{m:g}atr", m) for m in STOP_MULTIPLES] + [("flip", 0.0)]
    for rule, multiple in rules:
        busy_until = -1
        trades: list[Trade] = []
        for index, atr, context in signals:
            entry_index = index + 1
            if entry_index >= len(bars) or entry_index <= busy_until:
                continue
            if (
                bars[entry_index].start - bars[index].start
                != bars[index + 1].start - bars[index].start
            ):
                continue
            exit_price, reason, held = run_trade(
                bars, entry_index, side, atr, rule, multiple, flips
            )
            entry = bars[entry_index].open
            pnl = side * (exit_price - entry) - cost
            busy_until = entry_index + held - 1
            local = bars[index].start.astimezone(UTC)
            trades.append(
                Trade(
                    rule,
                    side,
                    local.isoformat(),
                    entry,
                    exit_price,
                    reason,
                    held,
                    pnl,
                    pnl / atr,
                    atr,
                    context.get("relvol"),
                    context.get("vwap_gap_atr"),
                    context.get("ema_gap_atr"),
                    _hour_ny(bars[index]),
                    bars[index].start.year,
                )
            )
        results[rule] = trades
    return results


def _hour_ny(bar: Bar) -> int:
    label = session_label(bar.start)
    from trader.discovery.volume_study import NEW_YORK

    return bar.start.astimezone(NEW_YORK).hour if label else -1


def stats(trades: list[Trade]) -> dict[str, Any]:
    if not trades:
        return {"trades": 0}
    wins = [t.pnl_atr for t in trades if t.pnl_atr > 0]
    losses = [-t.pnl_atr for t in trades if t.pnl_atr <= 0]
    equity = peak = drawdown = 0.0
    for trade in sorted(trades, key=lambda t: t.signal_time):
        equity += trade.pnl_atr
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return {
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 3),
        "mean_atr": round(mean(t.pnl_atr for t in trades), 3),
        "mean_points": round(mean(t.pnl_points for t in trades), 4),
        "total_atr": round(sum(t.pnl_atr for t in trades), 2),
        "profit_factor": round(sum(wins) / sum(losses), 2) if losses and sum(losses) else None,
        "max_drawdown_atr": round(drawdown, 2),
    }


def loser_study(trades: list[Trade]) -> dict[str, Any]:
    """Compare what the signal bar looked like for winners versus losers; no cause is invented."""

    def avg(items: list[Trade], field: str) -> float | None:
        values = [getattr(t, field) for t in items if getattr(t, field) is not None]
        return round(mean(values), 3) if values else None

    winners = [t for t in trades if t.pnl_atr > 0]
    losers = [t for t in trades if t.pnl_atr <= 0]
    by_hour: dict[int, list[float]] = defaultdict(list)
    for trade in trades:
        by_hour[trade.hour_ny].append(trade.pnl_atr)
    quick = [t for t in losers if t.bars_held <= 6]
    return {
        "winners": len(winners),
        "losers": len(losers),
        "signal_bar_means": {
            field: {"winners": avg(winners, field), "losers": avg(losers, field)}
            for field in ("relvol", "vwap_gap_atr", "ema_gap_atr", "atr")
        },
        "losers_stopped_within_6_bars": len(quick),
        "mean_atr_by_new_york_hour": {
            str(h): round(mean(v), 3) for h, v in sorted(by_hour.items())
        },
        "exit_reasons_of_losers": {
            r: sum(1 for t in losers if t.exit_reason == r) for r in {t.exit_reason for t in losers}
        },
    }


def report(results: dict[str, list[Trade]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for rule, trades in results.items():
        selection = [t for t in trades if t.year in SELECTION_YEARS]
        holdout = [t for t in trades if t.year in HOLDOUT_YEARS]
        out[rule] = {
            "all": stats(trades),
            "selection_2020_2023": stats(selection),
            "holdout_2024_2025": stats(holdout),
            "per_year": {
                str(y): stats([t for t in trades if t.year == y])
                for y in sorted({t.year for t in trades})
            },
            "loser_study_holdout": loser_study(holdout),
        }
    return out


def read_alpaca_prices(_hist: Path, alpaca_root: Path) -> Any:
    """Yield QQQ-like prices and volume from the Alpaca files themselves (the ETF's own bars)."""
    import pyarrow.parquet as pq  # type: ignore[import-untyped]

    for path in sorted(alpaca_root.glob("*/*.parquet")):
        rows = pq.read_table(
            path, columns=["ts_utc", "open", "high", "low", "close", "volume"]
        ).to_pylist()
        prices = {
            r["ts_utc"].astimezone(UTC): (r["open"], r["high"], r["low"], r["close"]) for r in rows
        }
        yield prices, {r["ts_utc"].astimezone(UTC): float(r["volume"]) for r in rows}


def run(lake: Path, source: str, timeframe: int, out: Path) -> dict[str, Any]:
    instrument = "NSXUSD" if source in ("NSXUSD", "QQQ") else source
    cost_key = "QQQ" if source == "QQQ" else instrument
    reader = read_alpaca_prices if source == "QQQ" else read_minutes
    bars: list[Bar] = []
    for prices, volumes in reader(lake / instrument / "1m", lake / "alpaca" / instrument / "1m"):
        bars.extend(build_bars(prices, volumes, timeframe))
    summary: dict[str, Any] = {
        "source": source,
        "timeframe_minutes": timeframe,
        "bars": len(bars),
        "costs": {},
    }
    for label, cost in zip(("lab", "stress"), COSTS[cost_key], strict=True):
        results = simulate(bars, cost)
        summary["costs"][label] = {"cost": cost, "rules": report(results)}
        if label == "lab":
            trades = results["stop_1.5atr"]
            holdout = [asdict(t) for t in trades if t.year in HOLDOUT_YEARS]
            out.mkdir(parents=True, exist_ok=True)
            (out / f"t338_trades_{source}_{timeframe}m_holdout.json").write_text(
                json.dumps(holdout)
            )
    (out / f"t338_{source}_{timeframe}m.json").write_text(json.dumps(summary))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", nargs="*", default=["NSXUSD", "QQQ"])
    parser.add_argument("--timeframes", nargs="*", type=int, default=[3, 5])
    args = parser.parse_args(argv)
    for source in args.sources:
        for timeframe in args.timeframes:
            result = run(args.lake, source, timeframe, args.out)
            print(json.dumps({"source": source, "tf": timeframe, "bars": result["bars"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
