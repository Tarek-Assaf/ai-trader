#!/usr/bin/env python3
"""Read-only reconstruction of closed-trade paths from retention exports and bars.

This is deliberately a research tool: it never imports execution, broker, control,
risk, or persistence code.  It reads PostgreSQL custom-format backups (via
``pg_restore``) or a JSON/JSONL trade export and immutable Parquet candles, then
writes a derived JSON/Markdown report only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import mean, median
from typing import Any

try:
    import pyarrow.dataset as ds  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - image supplies pyarrow
    ds = None  # type: ignore[assignment]


RETENTION_COLUMNS = (
    "id",
    "created_at",
    "cycle_id",
    "deal_id",
    "epic",
    "direction",
    "leg",
    "entry_at",
    "closed_at",
    "entry_price",
    "close_price",
    "size",
    "pnl",
    "close_reason",
    "plan",
    "entry_snapshot",
    "candle_path",
    "lifecycle",
)
ALIASES = {
    "US100": ("US100", "NAS100", "NSXUSD"),
    "NAS100": ("US100", "NAS100", "NSXUSD"),
    "NSXUSD": ("US100", "NAS100", "NSXUSD"),
    "GOLD": ("GOLD", "XAUUSD", "XAU"),
    "XAUUSD": ("GOLD", "XAUUSD", "XAU"),
    "XAU": ("GOLD", "XAUUSD", "XAU"),
}


@dataclass(frozen=True)
class Bar:
    at: datetime
    open: float
    high: float
    low: float
    close: float


def parse_time(value: Any) -> datetime | None:
    if value in (None, "", "\\N"):
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        result = datetime.fromisoformat(text)
    except ValueError:
        return None
    return result.replace(tzinfo=result.tzinfo or UTC).astimezone(UTC)


def _copy_unescape(value: str) -> str | None:
    if value == r"\N":
        return None
    out: list[str] = []
    index = 0
    while index < len(value):
        char = value[index]
        if char != "\\" or index + 1 == len(value):
            out.append(char)
            index += 1
            continue
        nxt = value[index + 1]
        escapes = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v", "\\": "\\"}
        if nxt in escapes:
            out.append(escapes[nxt])
            index += 2
        elif nxt in "01234567":
            match = re.match(r"[0-7]{1,3}", value[index + 1 :])
            assert match is not None
            out.append(chr(int(match.group(0), 8)))
            index += 1 + len(match.group(0))
        else:
            out.append(nxt)
            index += 2
    return "".join(out)


def _json_or_empty(value: Any) -> dict[str, Any] | list[Any]:
    if isinstance(value, dict | list):
        return value
    if not value:
        return {}
    try:
        decoded = json.loads(str(value))
    except (TypeError, ValueError):
        return {}
    return decoded if isinstance(decoded, dict | list) else {}


def load_dump(path: Path) -> list[dict[str, Any]]:
    """Read only ``trade_retention`` COPY rows from a pg_dump custom archive."""
    command = ["pg_restore", "--data-only", "--table=trade_retention", "-f", "-", str(path)]
    try:
        process = subprocess.run(command, check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeError(f"could not read backup {path}: {exc}") from exc
    rows: list[dict[str, Any]] = []
    in_copy = False
    for line in process.stdout.splitlines():
        if line.startswith("COPY public.trade_retention "):
            in_copy = True
            continue
        if not in_copy or line == r"\\.":
            continue
        values = next(csv.reader([line], delimiter="\t", quoting=csv.QUOTE_NONE))
        if len(values) != len(RETENTION_COLUMNS):
            continue
        decoded = [_copy_unescape(item) for item in values]
        row = dict(zip(RETENTION_COLUMNS, decoded, strict=True))
        rows.append(row)
    return rows


def load_trade_json(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    decoded = json.loads(text)
    if isinstance(decoded, dict):
        decoded = decoded.get("trades", [])
    if not isinstance(decoded, list):
        raise ValueError(f"{path} must contain a list of trade rows")
    return [item for item in decoded if isinstance(item, dict)]


def closed_rows(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only rows with a broker close; open retention is out of scope."""
    return [
        row
        for row in rows
        if row.get("closed_at") not in (None, "", r"\N")
        and row.get("close_price") not in (None, "", r"\N")
    ]


def normalise_trade(row: dict[str, Any], account: str) -> dict[str, Any]:
    snapshot = _json_or_empty(row.get("entry_snapshot"))
    plan = _json_or_empty(row.get("plan"))
    market_context = snapshot.get("market_context") if isinstance(snapshot, dict) else None
    context = dict(market_context) if isinstance(market_context, dict) else None
    return {
        "account": account,
        "account_id": row.get("account_id"),
        "deal_id": str(row.get("deal_id", "")),
        "cycle_id": str(row.get("cycle_id", "")),
        "epic": str(row.get("epic", "")),
        "direction": str(row.get("direction", "")).upper(),
        "entry_at": parse_time(row.get("entry_at")),
        "closed_at": parse_time(row.get("closed_at")),
        "entry_price": float(row["entry_price"]),
        "close_price": float(row["close_price"]),
        "size": float(row.get("size") or 0),
        "pnl": float(row.get("pnl") or 0),
        "close_reason": str(row.get("close_reason") or "unknown"),
        "plan": plan if isinstance(plan, dict) else {},
        "entry_snapshot": snapshot if isinstance(snapshot, dict) else {},
        "market_context": context,
        "alert_id": (
            context.get("alert_id")
            if isinstance(context, dict) and context.get("alert_id") is not None
            else snapshot.get("alert_id")
            if isinstance(snapshot, dict)
            else None
        ),
        "candle_path": _json_or_empty(row.get("candle_path")),
        "lifecycle": _json_or_empty(row.get("lifecycle")),
    }


def _parquet_paths(root: Path, epic: str) -> list[Path]:
    aliases = ALIASES.get(epic.upper(), (epic,))
    paths: set[Path] = set()
    for alias in aliases:
        for layout in (root / alias / "1m_capital", root / alias / "1m"):
            if layout.exists():
                paths.update(layout.rglob("*.parquet"))
    return sorted(paths)


def load_bars(root: Path, epic: str, start: datetime, end: datetime) -> list[Bar]:
    if ds is None:
        raise RuntimeError("pyarrow is required to read the candle lake")
    paths = _parquet_paths(root, epic)
    if not paths:
        return []
    dataset = ds.dataset([str(path) for path in paths], format="parquet")
    columns = set(dataset.schema.names)
    time_col = "ts_utc" if "ts_utc" in columns else "at" if "at" in columns else "timestamp"
    try:
        time_filter = (ds.field(time_col) >= start) & (ds.field(time_col) <= end)
        table = dataset.to_table(
            columns=[time_col, "open", "high", "low", "close"],
            filter=time_filter,
        )
    except (TypeError, ValueError):
        # A few legacy exports store timestamps as strings; keep the bounded
        # in-memory filter for those files rather than guessing a conversion.
        table = dataset.to_table(columns=[time_col, "open", "high", "low", "close"])
    result: list[Bar] = []
    for timestamp, opn, high, low, close in zip(
        table[time_col].to_pylist(),
        table["open"].to_pylist(),
        table["high"].to_pylist(),
        table["low"].to_pylist(),
        table["close"].to_pylist(),
        strict=True,
    ):
        at = parse_time(timestamp)
        if at is not None and start <= at <= end:
            result.append(Bar(at, float(opn), float(high), float(low), float(close)))
    return sorted(result, key=lambda item: item.at)


def risk_points(trade: dict[str, Any]) -> float | None:
    def numeric(value: Any) -> float | None:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return None
        return parsed if parsed > 0 else None

    entry = trade["entry_price"]
    plan = trade["plan"]
    for key in ("sl", "stop", "stop_loss", "stop_price"):
        value = numeric(plan.get(key))
        if value is not None:
            distance = abs(entry - value)
            if distance > 0:
                return distance
    snapshot = trade["entry_snapshot"]
    for key in ("stop", "sl", "stop_price"):
        value = numeric(snapshot.get(key))
        if value is not None:
            distance = abs(entry - value)
            if distance > 0:
                return distance
    return None


def compute_atr(bars: Iterable[Bar], signal_at: datetime, period: int = 14) -> float | None:
    """ATR from bars closed at/before signal_at; future bars are never consulted."""
    history = sorted((bar for bar in bars if bar.at <= signal_at), key=lambda item: item.at)
    if len(history) < period + 1:
        return None
    true_ranges: list[float] = []
    for previous, current in zip(history[-period - 1 : -1], history[-period:], strict=True):
        true_ranges.append(
            max(
                current.high - current.low,
                abs(current.high - previous.close),
                abs(current.low - previous.close),
            )
        )
    return sum(true_ranges) / period


def _target_hits(trade: dict[str, Any], bars: list[Bar]) -> list[str]:
    plan = trade["plan"]
    direction = trade["direction"]
    hits: list[str] = []
    targets = plan.get("targets")
    target_values: list[tuple[str, Any]] = (
        [(f"TP{index}", value) for index, value in enumerate(targets, 1)]
        if isinstance(targets, list)
        else [(name.upper(), plan.get(name)) for name in ("tp1", "tp2", "tp3")]
    )
    for name, value in target_values:
        try:
            target = float(value)
        except (TypeError, ValueError):
            continue
        hit = any((bar.high >= target if direction == "BUY" else bar.low <= target) for bar in bars)
        if hit:
            hits.append(name)
    return hits


def reconstruct(trades: list[dict[str, Any]], lake: Path) -> dict[str, Any]:
    output: list[dict[str, Any]] = []
    missing = 0
    for trade in trades:
        start = trade["entry_at"]
        end = trade["closed_at"]
        if start is None or end is None or end < start:
            missing += 1
            output.append(
                {
                    "account": trade["account"],
                    "deal_id": trade["deal_id"],
                    "cycle_id": trade["cycle_id"],
                    "alert_id": trade["alert_id"],
                    "entry_snapshot": trade["entry_snapshot"],
                    "market_context": trade["market_context"],
                    "plan": trade["plan"],
                    "candle_path": trade["candle_path"],
                    "lifecycle": trade["lifecycle"],
                    "status": "missing_times",
                }
            )
            continue
        # Read a bounded warm-up window for indicators, then keep the exact
        # entry-to-close path separate from that pre-entry history.
        history_bars = load_bars(
            lake,
            trade["epic"],
            start - timedelta(minutes=30),
            end,
        )
        bars = [bar for bar in history_bars if bar.at >= start]
        if not bars:
            missing += 1
        entry = trade["entry_price"]
        direction = trade["direction"]
        favourable = [
            ((bar.high - entry) if direction == "BUY" else (entry - bar.low)) for bar in bars
        ]
        adverse = [
            ((entry - bar.low) if direction == "BUY" else (bar.high - entry)) for bar in bars
        ]
        risk = risk_points(trade)

        def first_index(values: list[float]) -> int | None:
            return next((i for i, value in enumerate(values) if value > 0), None)

        fav_i = first_index(favourable)
        adv_i = first_index(adverse)
        signal = trade["entry_snapshot"].get("signal_bar")
        signal_at = parse_time(signal.get("at")) if isinstance(signal, dict) else start
        atr = compute_atr(history_bars, signal_at or start)
        output.append(
            {
                "account": trade["account"],
                "deal_id": trade["deal_id"],
                "cycle_id": trade["cycle_id"],
                "alert_id": trade["alert_id"],
                "account_id": trade.get("account_id"),
                "epic": trade["epic"],
                "direction": direction,
                "entry_at": start.isoformat(),
                "closed_at": end.isoformat(),
                "entry_price": entry,
                "close_price": trade["close_price"],
                "pnl": trade["pnl"],
                "close_reason": trade["close_reason"],
                # Preserve the original retention payload alongside derived
                # metrics so the row can be joined by cycle_id/alert_id without
                # losing plan, candle path, or lifecycle evidence.
                "entry_snapshot": trade["entry_snapshot"],
                "market_context": trade["market_context"],
                "plan": trade["plan"],
                "candle_path": trade["candle_path"],
                "lifecycle": trade["lifecycle"],
                "bar_count": len(bars),
                "mfe_points": max(favourable, default=None),
                "mae_points": max(adverse, default=None),
                "mfe_r": (max(favourable) / risk if risk and favourable else None),
                "mae_r": (max(adverse) / risk if risk and adverse else None),
                "time_to_first_favourable_seconds": (bars[fav_i].at - start).total_seconds()
                if fav_i is not None
                else None,
                "time_to_first_adverse_seconds": (bars[adv_i].at - start).total_seconds()
                if adv_i is not None
                else None,
                "targets_reached": _target_hits(trade, bars),
                "signal_atr": atr,
                "missing_bars": len(bars) == 0,
            }
        )
    by_account: dict[str, Any] = {}

    def metric(rows: list[dict[str, Any]], key: str) -> dict[str, float | int | None]:
        values = [float(item[key]) for item in rows if item.get(key) is not None]
        return {
            "count": len(values),
            "mean": round(mean(values), 8) if values else None,
            "median": round(median(values), 8) if values else None,
        }

    def outcome_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "count": len(rows),
            "mfe_points": metric(rows, "mfe_points"),
            "mae_points": metric(rows, "mae_points"),
            "mfe_r": metric(rows, "mfe_r"),
            "mae_r": metric(rows, "mae_r"),
            "time_to_first_adverse_seconds": metric(rows, "time_to_first_adverse_seconds"),
            "time_to_first_favourable_seconds": metric(rows, "time_to_first_favourable_seconds"),
        }

    for account in sorted({item["account"] for item in output}):
        rows = [item for item in output if item["account"] == account]
        winners = [item for item in rows if item.get("pnl", 0) > 0]
        losers = [item for item in rows if item.get("pnl", 0) < 0]
        by_account[account] = {
            "sample_size": len(rows),
            "winners": len(winners),
            "losers": len(losers),
            "missing_bar_paths": sum(item.get("missing_bars", False) for item in rows),
            "missing_bar_deals": [
                item.get("deal_id") for item in rows if item.get("missing_bars", False)
            ],
            "realized_pnl": round(sum(item.get("pnl", 0) for item in rows), 8),
            "outcomes": {
                "winners": outcome_summary(winners),
                "losers": outcome_summary(losers),
            },
        }
    return {
        "method": "read-only offline reconstruction from retention backup and 1m Parquet bars",
        "no_causality_claim": True,
        "missing_trade_count": missing,
        "accounts": by_account,
        "trades": output,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# T-342 offline trade-path reconstruction",
        "",
        "Read-only derived evidence; no causality is claimed.",
        "",
    ]
    lines.append("| Account | Trades | Winners | Losers | Missing bars | Realized P&L |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for account, summary in report["accounts"].items():
        values = (
            account,
            summary["sample_size"],
            summary["winners"],
            summary["losers"],
            summary["missing_bar_paths"],
            summary["realized_pnl"],
        )
        lines.append(
            f"| {values[0]} | {values[1]} | {values[2]} | {values[3]} | "
            f"{values[4]} | {values[5]:.2f} |"
        )
    lines += [
        "",
        f"Trades with missing timestamps or paths: {report['missing_trade_count']}",
        "",
        "## Winner versus loser path summary",
        "",
        "Values are mean / median; times are seconds from entry. "
        "Null means no value was available.",
        "",
        "| Account | Outcome | Count | MFE points | MAE points | MFE R | MAE R | "
        "First adverse (s) | First favourable (s) | Missing-bar deals |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    def fmt(summary: dict[str, Any], key: str) -> str:
        values = summary[key]
        return (
            f"{values['mean']:.2f} / {values['median']:.2f}"
            if values["mean"] is not None
            else "null"
        )

    for account, account_summary in report["accounts"].items():
        for outcome in ("winners", "losers"):
            summary = account_summary["outcomes"][outcome]
            missing = ", ".join(account_summary["missing_bar_deals"]) or "none"
            lines.append(
                f"| {account} | {outcome} | {summary['count']} | {fmt(summary, 'mfe_points')} | "
                f"{fmt(summary, 'mae_points')} | {fmt(summary, 'mfe_r')} | "
                f"{fmt(summary, 'mae_r')} | "
                f"{fmt(summary, 'time_to_first_adverse_seconds')} | "
                f"{fmt(summary, 'time_to_first_favourable_seconds')} | {missing} |"
            )
    lines += ["", "Per-trade details are in the JSON artifact."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-dump", type=Path)
    parser.add_argument("--account02-dump", type=Path)
    parser.add_argument(
        "--trades-json", type=Path, action="append", help="JSON/JSONL export; repeat for accounts"
    )
    parser.add_argument("--lake", type=Path, default=Path("/workspace/data/lake"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("docs/evidence/t342_offline_trade_path_reconstruction.json"),
    )
    parser.add_argument("--account02-out-name", default="Account 02")
    args = parser.parse_args(argv)
    rows: list[dict[str, Any]] = []
    if args.trades_json:
        for index, path in enumerate(args.trades_json):
            account = "Account 02" if index else "Account 01"
            rows.extend(normalise_trade(row, account) for row in closed_rows(load_trade_json(path)))
    else:
        if not args.main_dump or not args.account02_dump:
            parser.error("provide --main-dump and --account02-dump, or repeat --trades-json")
        rows.extend(
            normalise_trade(row, "Account 01") for row in closed_rows(load_dump(args.main_dump))
        )
        rows.extend(
            normalise_trade(row, args.account02_out_name)
            for row in closed_rows(load_dump(args.account02_dump))
        )
    report = reconstruct(rows, args.lake)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.out.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "out": str(args.out),
                "markdown": str(args.out.with_suffix(".md")),
                "accounts": report["accounts"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
