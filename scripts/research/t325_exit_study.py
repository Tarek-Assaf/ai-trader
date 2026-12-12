"""Run the T-325 exit comparison from preserved T-323 reaction results.

This is deliberately read-only: it loads the existing T-323 JSON to select only
surviving/tentative entry families, then evaluates exits on the same historical
bars without touching configuration, broker or execution state.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from t323_study import (
    DEFAULT_COSTS_BY_INSTRUMENT,
    _exit_study,
    _load_history,
    split_window,
)

from trader.discovery.indicator_study import t323_events


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--t323-dir", type=Path, required=True)
    parser.add_argument("--lake", default="/workspace/data/lake")
    parser.add_argument("--holdout", default="/workspace/data/holdout")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, object] = {"runs": [], "source": str(args.t323_dir)}
    for instrument in ("NSXUSD", "XAUUSD"):
        for timeframe in (3, 5):
            source = json.loads((args.t323_dir / f"{instrument}_{timeframe}m.json").read_text())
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
            # Older research images predate the keyword; keep the helper
            # runnable there and filter the returned catalog to the first
            # slice when necessary.
            try:
                events = t323_events(candles, grid=False)
            except TypeError as exc:
                if "grid" not in str(exc):
                    raise
                events = [
                    event
                    for event in t323_events(candles)
                    if event.concept.startswith(("ema9", "vwap_eq", "avwap_eq"))
                    or event.concept.startswith("ema_9")
                ]
            cost_runs = []
            for index, cost in enumerate(DEFAULT_COSTS_BY_INSTRUMENT[instrument]):
                source_run = source["runs"][index]
                eligible = {
                    (row["concept"], int(row["direction"]), row["session"])
                    for row in source_run["reactions"]
                    if row.get("verdict") in {"survives", "tentative"}
                }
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
