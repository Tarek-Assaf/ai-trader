"""Run the T-325 exit comparison from preserved T-323 reaction results.

This is deliberately read-only: it loads the existing T-323 JSON to select only
surviving/tentative entry families, then evaluates exits on the same historical
bars without touching configuration, broker or execution state.
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path

from t323_study import (
    DEFAULT_COSTS_BY_INSTRUMENT,
    _exit_study,
    _load_history,
    _session,
    split_window,
)

from trader.discovery.indicator_study import t323_events


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--t323-dir", type=Path, required=True)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--instrument", choices=("NSXUSD", "XAUUSD"))
    parser.add_argument("--timeframe", type=int, choices=(3, 5))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, object] = {
        "runs": [],
        "source": str(args.t323_dir),
        "source_commit": args.source_commit,
        "command": " ".join(shlex.quote(value) for value in sys.argv),
    }
    instruments = (args.instrument,) if args.instrument else ("NSXUSD", "XAUUSD")
    timeframes = (args.timeframe,) if args.timeframe else (3, 5)
    for instrument in instruments:
        for timeframe in timeframes:
            source = json.loads((args.t323_dir / f"{instrument}_{timeframe}m.json").read_text())
            source_run = source["runs"][0]
            eligible = {
                (row["concept"], int(row["direction"]), row["session"])
                for row in source_run["reactions"]
                if row.get("verdict") in {"survives", "tentative"}
            }
            if not eligible:
                empty = {
                    "rows": [],
                    "excursions": [],
                    "s1_gap_skipped": 0,
                    "s1_gap_skipped_by_year": {},
                }
                cost_runs = [
                    {"cost_points": cost, "eligible_keys": [], "selection": empty, "holdout": empty}
                    for cost in DEFAULT_COSTS_BY_INSTRUMENT[instrument]
                ]
                path = args.out_dir / f"{instrument}_{timeframe}m.json"
                path.write_text(
                    json.dumps(
                        {
                            "instrument": instrument,
                            "timeframe": timeframe,
                            "history_candles": 0,
                            "cost_runs": cost_runs,
                        },
                        indent=2,
                        sort_keys=True,
                    )
                )
                summary["runs"].append(
                    {"instrument": instrument, "timeframe": timeframe, "path": str(path)}
                )
                continue
            candles = split_window(
                _load_history(
                    Path(args.lake),
                    Path(args.holdout),
                    Path("config/strategy_lab.yaml"),
                    instrument,
                    timeframe,
                ),
                (2020, 2025),
            )
            # T-325 only evaluates the T-323 first slice (rejections plus the
            # EMA-9/VWAP cross family); do not generate the full T-329 grid.
            try:
                events = t323_events(candles, grid=False)
            except TypeError as exc:
                raise RuntimeError(
                    "T-325 requires a source tree whose t323_events accepts grid=False"
                ) from exc
            cost_runs = []
            # Eligibility is selected at the first (lower) cost and then
            # held fixed so the cost-6/2.4 comparison uses the same rows.
            available = {
                (event.concept, event.direction, _session(candles[event.index].ts_utc))
                for event in events
                if 0 <= event.index < len(candles)
            }
            missing = sorted(eligible - available)
            if missing:
                raise RuntimeError(
                    f"T-325 eligible keys have no first-slice events for {instrument} "
                    f"{timeframe}m: {missing}"
                )
            for cost in DEFAULT_COSTS_BY_INSTRUMENT[instrument]:
                train = _exit_study(
                    candles,
                    events,
                    instrument=instrument,
                    timeframe=timeframe,
                    cost_points=cost,
                    years=(2020, 2023),
                    eligible_keys=eligible,
                )
                holdout = _exit_study(
                    candles,
                    events,
                    instrument=instrument,
                    timeframe=timeframe,
                    cost_points=cost,
                    years=(2024, 2025),
                    eligible_keys=eligible,
                )
                cost_runs.append(
                    {
                        "cost_points": cost,
                        "eligible_keys": sorted(eligible),
                        "selection": train,
                        "holdout": holdout,
                    }
                )
            path = args.out_dir / f"{instrument}_{timeframe}m.json"
            path.write_text(
                json.dumps(
                    {
                        "instrument": instrument,
                        "timeframe": timeframe,
                        "history_candles": len(candles),
                        "cost_runs": cost_runs,
                    },
                    indent=2,
                    sort_keys=True,
                )
            )
            summary["runs"].append(
                {"instrument": instrument, "timeframe": timeframe, "path": str(path)}
            )
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
