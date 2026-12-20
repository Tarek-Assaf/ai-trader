"""Read-only exit comparison for the T-337 EMA9/VWAP volume-short proposal."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any

from trader.discovery.volume_study import Bar, Features, build_bars, read_minutes


def load_bars(lake: Path) -> list[Bar]:
    bars: list[Bar] = []
    for prices, volumes in read_minutes(lake / "NSXUSD" / "1m", lake / "alpaca" / "NSXUSD" / "1m"):
        bars.extend(build_bars(prices, volumes, 3))
    return sorted(bars, key=lambda bar: bar.start)


def signal_series(bars: list[Bar]) -> tuple[list[int], list[float | None], list[float | None]]:
    state = Features()
    signals: list[int] = []
    gaps: list[float | None] = []
    atrs: list[float | None] = []
    for index, bar in enumerate(bars):
        emitted = state.update(bar)
        gaps.append(state.prev_ema_gap)
        atrs.append(state.atr)
        if ("ema9_vwap_cross_volume", -1) in emitted:
            signals.append(index)
    return signals, gaps, atrs


def exit_one(
    bars: list[Bar],
    entry_i: int,
    entry: float,
    stop: float,
    gaps: list[float | None],
    rule: str,
    horizon: int,
) -> tuple[float, int, str] | None:
    end = min(len(bars) - 1, entry_i + horizon)
    for i in range(entry_i, end + 1):
        bar = bars[i]
        if bar.high >= stop:
            return stop, i, "stop"
        if (
            rule == "flip"
            and i > entry_i
            and gaps[i - 1] is not None
            and gaps[i] is not None
            and gaps[i - 1] <= 0 < gaps[i]
        ):
            return bar.close, i, "flip"
    # A stop/flip that never fires still exits at the horizon close. Dropping
    # these rows would introduce survivorship bias into the comparison.
    return bars[end].close, end, "time"


def study(bars: list[Bar], costs: tuple[float, ...]) -> dict[str, Any]:
    signals, gaps, atrs = signal_series(bars)
    result: dict[str, Any] = {"signals": len(signals), "costs": {}}
    rules = (
        ("time_18", "time", 6, None),
        ("time_36", "time", 12, None),
        ("time_54", "time", 18, None),
        ("time_108", "time", 36, None),
        ("flip_108", "flip", 36, None),
        ("atr_1x_108", "stop", 36, 1.0),
        ("atr_1_5x_108", "stop", 36, 1.5),
        ("atr_2x_108", "stop", 36, 2.0),
    )
    for cost in costs:
        cost_rows: dict[str, Any] = {}
        for name, kind, horizon, multiple in rules:
            rows: list[dict[str, Any]] = []
            for signal_i in signals:
                entry_i = signal_i + 1
                if entry_i >= len(bars) or atrs[signal_i] is None:
                    continue
                year = bars[signal_i].start.year
                if year not in range(2020, 2026):
                    continue
                entry = bars[entry_i].open
                atr = float(atrs[signal_i])
                # A large sentinel stop is used for time/flip exits; no stop result is claimed for those rules.
                stop = entry + atr * (multiple if multiple is not None else 100.0)
                exited = exit_one(bars, entry_i, entry, stop, gaps, kind, horizon)
                if exited is None:
                    continue
                exit_price, exit_i, reason = exited
                pnl = entry - exit_price - cost
                rows.append(
                    {
                        "year": year,
                        "pnl_points": pnl,
                        "atr": pnl / atr,
                        "reason": reason,
                        "entry_at": bars[entry_i].start.isoformat(),
                        "exit_at": bars[exit_i].start.isoformat(),
                    }
                )
            for label, years in (("selection", range(2020, 2024)), ("holdout", range(2024, 2026))):
                sample = [row for row in rows if row["year"] in years]
                cost_rows.setdefault(name, {})[label] = {
                    "events": len(sample),
                    "mean_points": mean(row["pnl_points"] for row in sample) if sample else None,
                    "mean_atr": mean(row["atr"] for row in sample) if sample else None,
                    "wins": sum(row["pnl_points"] > 0 for row in sample),
                    "losses": sum(row["pnl_points"] <= 0 for row in sample),
                    "years_positive": [
                        year
                        for year in years
                        if any(row["year"] == year and row["pnl_points"] > 0 for row in sample)
                    ],
                }
        result["costs"][str(cost)] = cost_rows
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lake", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bars = load_bars(args.lake)
    payload = {
        "instrument": "NSXUSD",
        "timeframe": "3m",
        "selection_years": [2020, 2021, 2022, 2023],
        "holdout_years": [2024, 2025],
        "bars": len(bars),
        "study": study(bars, (4.0, 6.0)),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(
        json.dumps(
            {"bars": len(bars), "signals": payload["study"]["signals"], "out": str(args.out)}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
