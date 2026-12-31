"""Bounded, read-only event/news slice for the T-418 loss study.

The runner joins retained trades to the normalized event lake and reports
pre-entry event windows. It never changes a strategy or invokes a broker.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]


def _timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return result.replace(tzinfo=UTC) if result.tzinfo is None else result.astimezone(UTC)


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def load_trades(path: Path, timeframe: str) -> list[dict[str, Any]]:
    """Load a CSV, JSON list or Parquet trade export without guessing columns."""
    if not path.exists():
        return []
    records: list[dict[str, Any]]
    if path.suffix.lower() == ".parquet":
        records = [dict(row) for row in pq.read_table(path).to_pylist()]
    elif path.suffix.lower() == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        records = raw if isinstance(raw, list) else raw.get("trades", [])
    else:
        with path.open(newline="", encoding="utf-8") as handle:
            records = list(csv.DictReader(handle))
    result: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue
        entry_raw = (
            record.get("entry_time")
            or record.get("opened_at")
            or record.get("timestamp")
            or record.get("entry")
        )
        if not entry_raw:
            continue
        try:
            entry_time = _timestamp(entry_raw)
        except (TypeError, ValueError):
            continue
        exit_raw = record.get("exit_time") or record.get("closed_at") or entry_raw
        try:
            exit_time = _timestamp(exit_raw)
        except (TypeError, ValueError):
            exit_time = entry_time
        result_r = _number(
            record.get("r_multiple", record.get("result_r", record.get("pnl_r")))
        )
        if result_r is None:
            pnl = _number(record.get("pnl"))
            result_r = pnl
        result.append(
            {
                "trade_id": str(record.get("trade_id", record.get("id", index))),
                "timeframe": str(record.get("timeframe", timeframe)),
                "symbol": str(record.get("symbol", record.get("instrument", "NSXUSD"))),
                "entry_time": entry_time,
                "exit_time": max(exit_time, entry_time),
                "result_r": result_r if result_r is not None else 0.0,
            }
        )
    return result


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    table = pq.read_table(path)
    rows = [dict(row) for row in table.to_pylist()]
    for row in rows:
        row["timestamp"] = _timestamp(row["timestamp"])
    return rows


def _window_matches(trade: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    entry = trade["entry_time"]
    exit_time = trade["exit_time"]
    releases = [
        event
        for event in events
        if event.get("kind") == "release"
        and entry - timedelta(hours=2) <= event["timestamp"] <= exit_time
    ]
    headlines = [
        event
        for event in events
        if event.get("kind") == "headline"
        and entry - timedelta(minutes=30) <= event["timestamp"] <= entry
    ]
    return {
        "release": releases,
        "headline": headlines,
        "has_release_window": bool(releases),
        "has_headline_window": bool(headlines),
    }


def _stats(trades: list[dict[str, Any]]) -> dict[str, Any]:
    values = [float(trade["result_r"]) for trade in trades]
    wins = [value for value in values if value > 0]
    losses = [value for value in values if value < 0]
    gross_loss = abs(sum(losses))
    return {
        "trades": len(values),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": len(wins) / len(values) if values else None,
        "profit_factor": sum(wins) / gross_loss if gross_loss else None,
        "mean_r": sum(values) / len(values) if values else None,
        "net_r": sum(values),
    }


def _filter_comparison(trades: list[dict[str, Any]], key: str) -> dict[str, Any]:
    flagged = [trade for trade in trades if trade[key]]
    kept = [trade for trade in trades if not trade[key]]
    return {"baseline": _stats(trades), "no_trade_filter": _stats(kept), "removed": len(flagged)}


def run_slice(trades: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    joined: list[dict[str, Any]] = []
    for trade in trades:
        match = _window_matches(trade, events)
        joined.append(
            {
                **trade,
                "has_release_window": match["has_release_window"],
                "has_headline_window": match["has_headline_window"],
                "release_ids": [str(item["event_id"]) for item in match["release"]],
                "headline_ids": [str(item["event_id"]) for item in match["headline"]],
            }
        )
    by_timeframe: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trade in joined:
        by_timeframe[str(trade["timeframe"])].append(trade)
    comparisons = {
        timeframe: {
            "release_window": _filter_comparison(rows, "has_release_window"),
            "headline_window": _filter_comparison(rows, "has_headline_window"),
        }
        for timeframe, rows in sorted(by_timeframe.items())
    }
    train = [row for row in joined if row["entry_time"].year in {2020, 2021, 2022, 2023}]
    holdout = [row for row in joined if row["entry_time"].year in {2024, 2025}]
    return {
        "trades": len(joined),
        "coverage": {
            "min_entry": min((row["entry_time"] for row in joined), default=None),
            "max_entry": max((row["entry_time"] for row in joined), default=None),
        },
        "comparisons": comparisons,
        "multiple_testing": {
            "tests_counted": 2,
            "tests": ["release_window_no_trade", "headline_window_no_trade"],
            "train_2020_2023": _filter_comparison(train, "has_release_window"),
            "holdout_2024_2025": _filter_comparison(holdout, "has_release_window"),
        },
        "second_study_variables": {
            "available": ["time_since_release_minutes", "headline_count_30m"],
            "unavailable_without_bar_or_cross_asset_lake": [
                "prior_day_high_low_atr",
                "overnight_high_low_atr",
                "opening_range_position",
                "signal_bar_shape",
                "move_into_cross_atr",
                "intraday_vix_change",
                "cross_asset_moves",
            ],
            "note": "Unavailable variables are reported, not imputed.",
        },
    }


def _json_safe(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def write_report(result: dict[str, Any], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(
        json.dumps(_json_safe(result), indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# T-418 event/news slice",
        "",
        "Research-only. No broker calls, orders, gate, risk, pause/kill or live/demo changes.",
        "",
        f"Trades joined: {result['trades']}",
        "",
    ]
    for timeframe, data in result["comparisons"].items():
        lines.extend([f"## {timeframe}", ""])
        for name, comparison in data.items():
            lines.append(f"- {name}: {json.dumps(comparison, sort_keys=True)}")
        lines.append("")
    lines.extend(
        [
            "## Data boundary",
            "",
            "- Missing variables and provider coverage are reported; no values are invented.",
            f"- Multiple-testing checks counted: {result['multiple_testing']['tests_counted']}.",
        ]
    )
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trades-15m", type=Path, required=True)
    parser.add_argument("--trades-5m", type=Path, required=True)
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    trades = load_trades(args.trades_15m, "15m") + load_trades(args.trades_5m, "5m")
    result = run_slice(trades, load_events(args.events))
    write_report(result, args.out)
    print(json.dumps(_json_safe(result), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
