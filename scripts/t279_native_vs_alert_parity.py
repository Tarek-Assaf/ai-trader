#!/usr/bin/env python3
"""Read-only replay of Tai native signals against recorded TradingView alerts.

The script deliberately has no broker, order, control, risk, or lease imports.  It
reads either a JSONL export of append-only ``audit_log`` rows or a database through
SQLAlchemy, records complete Capital.com lake metadata, and replays a bounded
pre-window warm-up for both higher-timeframe modes.  A JSONL export is preferred
for an offline review because it makes the exact input auditable and keeps
credentials out of the report.
"""

from __future__ import annotations

import argparse
import inspect
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

try:
    import pyarrow.parquet as pq  # type: ignore[import-untyped]
except ImportError as exc:  # pragma: no cover - runtime image supplies pyarrow
    pq = None  # type: ignore[assignment]
    _PYARROW_ERROR = exc

try:
    from trader.experiments.tai_wiring import (
        REFRESH_BARS,
        TaiMinuteBar,
        TaiSignalProvider,
        ThreeMinuteBarBuilder,
        _features,
    )
except ModuleNotFoundError:  # pragma: no cover - direct invocation from repo root
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from trader.experiments.tai_wiring import (
        REFRESH_BARS,
        TaiMinuteBar,
        TaiSignalProvider,
        ThreeMinuteBarBuilder,
        _features,
    )


DEFAULT_START = datetime(2026, 11, 3, 16, 19, tzinfo=UTC)
EPIC_ALIASES = {
    "US100": {"US100", "NAS100", "NSXUSD"},
    "GOLD": {"GOLD", "XAUUSD", "XAU"},
}
LAKE_EPIC_ALIASES = {
    "US100": {"US100", "NAS100", "NSXUSD"},
    "GOLD": {"GOLD", "XAUUSD", "XAU"},
}


@dataclass(frozen=True, slots=True)
class Alert:
    account: str
    at: datetime
    epic: str
    direction: str
    cycle_id: str | None
    bar_close: str | None


def parse_time(value: object) -> datetime:
    stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return stamp.astimezone(UTC)


def _payload(row: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = row.get("payload")
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            payload = {}
    return payload if isinstance(payload, Mapping) else row


def _normalise_epic(value: object) -> str:
    raw = str(value or "").upper()
    for canonical, aliases in EPIC_ALIASES.items():
        if raw in aliases:
            return canonical
    return raw


def _normalise_direction(value: object) -> str:
    raw = str(value or "").upper()
    return "BUY" if raw in {"BUY", "LONG"} else "SELL" if raw in {"SELL", "SHORT"} else raw


def load_alerts(path: Path, start: datetime, end: datetime | None) -> tuple[Alert, ...]:
    """Load only recorded external-signal/entry rows; never create an alert."""
    result: list[Alert] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                payload = _payload(row)
                at = parse_time(row.get("created_at", payload.get("alert_time")))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"invalid alert row {line_number}: {exc}") from exc
            if at < start or (end is not None and at > end):
                continue
            event_type = str(row.get("event_type", payload.get("event", "external_signal")))
            if event_type not in {"external_signal", "entry", "tradingview_alert"}:
                continue
            direction = _normalise_direction(payload.get("direction", row.get("direction")))
            epic = _normalise_epic(payload.get("epic", row.get("epic")))
            if direction not in {"BUY", "SELL"} or not epic:
                continue
            result.append(
                Alert(
                    str(row.get("account", payload.get("account", "unknown"))),
                    at,
                    epic,
                    direction,
                    str(row.get("cycle_id", payload.get("cycle_id")))
                    if row.get("cycle_id", payload.get("cycle_id"))
                    else None,
                    str(payload.get("bar_close")) if payload.get("bar_close") is not None else None,
                )
            )
    return tuple(sorted(result, key=lambda item: item.at))


def load_alerts_from_db(url: str, start: datetime, end: datetime | None) -> tuple[Alert, ...]:
    """Read audit rows in a read-only SQL transaction (the URL is never printed)."""
    try:
        from sqlalchemy import create_engine, select

        from trader.core.db import tables
    except ImportError as exc:  # pragma: no cover - CI/runtime dependency
        raise RuntimeError(
            "SQLAlchemy and the application package are required for --db-url"
        ) from exc
    engine = create_engine(url, pool_pre_ping=True)
    table = tables["audit_log"]
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        rows = connection.execute(
            select(table.c.created_at, table.c.event_type, table.c.payload, table.c.cycle_id)
            .where(table.c.created_at >= start)
            .order_by(table.c.created_at, table.c.sequence)
        ).mappings()
        exported = [dict(row) for row in rows]
    temporary = Path(__file__).with_name(".t279_alert_export.jsonl")
    try:
        temporary.write_text(
            "\n".join(json.dumps(row, default=str) for row in exported), encoding="utf-8"
        )
        return load_alerts(temporary, start, end)
    finally:
        temporary.unlink(missing_ok=True)


def _lake_paths(root: Path, epic: str) -> tuple[Path, ...]:
    """Find Capital.com parquet layouts used by the recorder and review exports.

    Production stores the historical lake as ``data/lake/<epic>/1m/YYYY/*.parquet``;
    the T-279 review export used ``<epic>/1m_capital``.  Supporting both layouts is
    read-only and keeps the replay independent of the deployment's mount point.
    """
    aliases = LAKE_EPIC_ALIASES.get(epic, {epic})
    paths: set[Path] = set()
    for alias in aliases:
        for directory in (
            root / alias / "1m_capital",
            root / alias / "1m",
            root / "data" / "lake" / alias / "1m",
            root / "data" / "lake" / alias / "1m_capital",
        ):
            if directory.is_dir():
                paths.update(directory.rglob("*.parquet"))
    if not paths:
        paths.update(root.glob("**/1m_capital/**/*.parquet"))
        paths.update(root.glob("**/data/lake/*/1m/**/*.parquet"))
    return tuple(sorted(paths))


def _path_in_window(path: Path, start: datetime | None, end: datetime | None) -> bool:
    """Use the recorder's YYYY/MM path to skip out-of-window parquet files."""
    if start is None and end is None:
        return True
    try:
        month = datetime(int(path.parent.name), int(path.stem), 1, tzinfo=UTC)
    except ValueError:
        return True
    if end is not None and month > end:
        return False
    if start is not None:
        next_month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
        if next_month <= start:
            return False
    return True


def load_minutes(
    root: Path,
    epic: str,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> tuple[TaiMinuteBar, ...]:
    if pq is None:
        raise RuntimeError("pyarrow is required to read the Capital.com lake") from _PYARROW_ERROR
    paired: dict[datetime, dict[str, Mapping[str, Any]]] = defaultdict(dict)
    singles: dict[datetime, Mapping[str, Any]] = {}
    for path in _lake_paths(root, epic):
        if not _path_in_window(path, start, end):
            continue
        names = set(pq.ParquetFile(path).schema.names)
        required = {"ts_utc", "open", "high", "low", "close"}
        if not required.issubset(names):
            continue
        columns = sorted(required | ({"side", "epic", "volume"} & names))
        for row in pq.read_table(path, columns=columns).to_pylist():
            stamp = parse_time(row["ts_utc"]).replace(second=0, microsecond=0)
            recorded = str(row.get("epic") or "").upper()
            if recorded and recorded not in EPIC_ALIASES.get(epic, {epic}):
                continue
            side = str(row.get("side") or "").lower()
            if side in {"bid", "ask"}:
                paired[stamp][side] = row
            else:
                singles[stamp] = row
    rows: list[TaiMinuteBar] = []
    source = paired if paired else {stamp: {"single": row} for stamp, row in singles.items()}
    for stamp in sorted(source):
        members = source[stamp]
        if "single" in members:
            row = members["single"]
            values = [row[name] for name in ("open", "high", "low", "close")]
            volume = row.get("volume", 0)
        elif "bid" in members and "ask" in members:
            bid, ask = members["bid"], members["ask"]
            values = [
                (float(bid[name]) + float(ask[name])) / 2.0
                for name in ("open", "high", "low", "close")
            ]
            volume = 0
        else:
            continue
        rows.append(
            TaiMinuteBar(
                stamp, epic, *(Decimal(str(value)) for value in values), volume=Decimal(str(volume))
            )
        )
    return tuple(rows)


def lake_minute_rows(root: Path, epic: str) -> int:
    """Return the complete lake row count from parquet metadata only."""
    if pq is None:
        raise RuntimeError("pyarrow is required to read the Capital.com lake") from _PYARROW_ERROR
    return sum(pq.ParquetFile(path).metadata.num_rows for path in _lake_paths(root, epic))


def build_bars(minutes: Iterable[TaiMinuteBar], epic: str) -> tuple[Any, ...]:
    return ThreeMinuteBarBuilder(epic).extend(minutes)


def _json_value(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value)
    return value


def gate_inputs(
    bars: Sequence[Any],
    index: int,
    direction: str,
    features: Mapping[str, Sequence[Any]] | None = None,
) -> dict[str, object]:
    features = features or _features(bars, ha_mode="closed")
    values: dict[str, object] = {"bar_close": _json_value(bars[index].close)}
    for name in ("ha_open", "ha_close", "ema", "adx", "plus_di", "minus_di", "atr", "vwap"):
        values[name] = _json_value(features[name][index])
    values["direction"] = direction
    return values


def replay(
    bars: Sequence[Any], alerts: Sequence[Alert], mode: str, start: datetime, end: datetime | None
) -> dict[str, object]:
    # ``TaiSignalProvider.__call__`` intentionally recomputes the complete feature
    # series for live correctness.  A full-lake audit would make that O(n²), so this
    # read-only replay computes the exact same feature arrays once and advances the
    # provider's virtual trade chain over them.  No production execution path uses
    # this private diagnostic shortcut.
    bars = tuple(bars)
    features = _features(bars, ha_mode=mode)
    provider = TaiSignalProvider(minimum_history=300, ha_mode=mode)
    step_accepts_refresh = len(inspect.signature(provider._step_chain).parameters) >= 4
    native: list[dict[str, object]] = []
    failure_by_bar: dict[tuple[str, datetime], str | None] = {}
    replay_epics = {_normalise_epic(bar.epic) for bar in bars}
    for index, bar in enumerate(bars):
        if index + 1 < provider.minimum_history:
            failure_by_bar[(bar.epic.upper(), bar.at)] = "ema200"
            continue
        exit_index = provider._chain_last_exit_index
        refresh_ready = exit_index is not None and index - exit_index >= REFRESH_BARS
        if step_accepts_refresh:
            signal, gate = provider._step_chain(bars, features, index, refresh_ready)
        else:  # compatibility with the deployed pre-T-286 provider image
            signal, gate = provider._step_chain(bars, features, index)
        provider._chain_next = index + 1
        latest_atr = features["atr"][index]
        provider._latest_atr = Decimal(str(latest_atr)) if latest_atr else None
        failure_by_bar[(bar.epic.upper(), bar.at)] = gate
        if signal is not None and bar.at >= start and (end is None or bar.at <= end):
            native.append(
                {
                    "at": bar.at.isoformat(),
                    "epic": _normalise_epic(bar.epic),
                    "direction": signal.direction.value,
                    "entry": _json_value(signal.entry),
                    "stop": _json_value(signal.stop),
                }
            )
    by_epic: dict[str, list[Alert]] = defaultdict(list)
    for alert in alerts:
        if alert.epic in replay_epics:
            by_epic[alert.epic].append(alert)
    native_by_epic: dict[str, list[dict[str, object]]] = defaultdict(list)
    for item in native:
        native_by_epic[str(item["epic"])].append(item)
    per_epic: dict[str, object] = {}
    for epic, epic_alerts in by_epic.items():
        candidates = native_by_epic.get(epic, [])
        used: set[int] = set()
        matched: list[dict[str, object]] = []
        unmatched: list[dict[str, object]] = []
        for alert in epic_alerts:
            options = [
                (index, item)
                for index, item in enumerate(candidates)
                if index not in used
                and item["direction"] == alert.direction
                and abs((parse_time(str(item["at"])) - alert.at).total_seconds()) <= 180
            ]
            if options:
                index, item = min(
                    options,
                    key=lambda pair: abs(
                        (parse_time(str(pair[1]["at"])) - alert.at).total_seconds()
                    ),
                )
                used.add(index)
                matched.append(
                    {
                        "alert": alert.__dict__
                        if hasattr(alert, "__dict__")
                        else {
                            "at": alert.at.isoformat(),
                            "direction": alert.direction,
                            "epic": alert.epic,
                            "account": alert.account,
                        },
                        "native": item,
                    }
                )
                continue
            nearby = min(
                (bar for bar in bars if _normalise_epic(bar.epic) == epic),
                key=lambda bar: abs((bar.at - alert.at).total_seconds()),
                default=None,
            )
            gate = (
                failure_by_bar.get((nearby.epic.upper(), nearby.at)) if nearby else "no_replay_bar"
            )
            unmatched.append(
                {
                    "account": alert.account,
                    "at": alert.at.isoformat(),
                    "direction": alert.direction,
                    "cycle_id": alert.cycle_id,
                    "bar_close": alert.bar_close,
                    "first_failing_gate": gate or "native_signal",
                    "gate_inputs": gate_inputs(bars, bars.index(nearby), alert.direction, features)
                    if nearby
                    else {},
                }
            )
        extras = [item for index, item in enumerate(candidates) if index not in used]
        per_epic[epic] = {
            "alerts": len(epic_alerts),
            "matched": len(matched),
            "unmatched": unmatched,
            "native_signals_without_alert": extras,
        }
    return {"mode": mode, "native_signals": native, "by_epic": per_epic}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake-root", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--alerts-jsonl", type=Path)
    source.add_argument("--db-url", help="read-only SQLAlchemy URL; never printed")
    parser.add_argument("--start", type=parse_time, default=DEFAULT_START)
    parser.add_argument("--end", type=parse_time)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    alerts = (
        load_alerts(args.alerts_jsonl, args.start, args.end)
        if args.alerts_jsonl
        else load_alerts_from_db(args.db_url, args.start, args.end)
    )
    result: dict[str, object] = {
        "task": "T-279",
        "read_only": True,
        "alerts_since": args.start.isoformat(),
        "alert_count": len(alerts),
        "alert_accounts": Counter(alert.account for alert in alerts),
        "warmup": {},
        "modes": {},
        "pine_notes": [
            "TP is tested before SL on the same bar (optimistic).",
            "A BE exit after TP1/TP2 is booked +1R/+2R.",
            (
                "request.security(..., lookahead_off) shows the forming HTF bar live but only "
                "the finished bar in history; live signals can repaint vs history."
            ),
        ],
    }
    for epic in sorted(EPIC_ALIASES):
        full_lake_minutes = lake_minute_rows(args.lake_root, epic)
        # Full-lake metadata is retained in the evidence, while the signal replay
        # uses a bounded three-day pre-window.  This keeps the audit deterministic
        # and bounded on the VM; EMA/ADX/HA all have materially shorter warm-ups.
        replay_start = args.start - timedelta(days=3)
        minutes = load_minutes(args.lake_root, epic, start=replay_start, end=args.end)
        bars = build_bars(minutes, epic)
        minute_count = len(minutes)
        # The one-minute source is only needed to construct the 3-minute series;
        # retaining both copies would multiply the memory cost of a full historical
        # replay on the VM.
        del minutes
        warmup = sum(bar.at < args.start for bar in bars)
        result["warmup"][epic] = {
            "minute_bars": minute_count,
            "full_lake_minute_bars": full_lake_minutes,
            "full_lake_three_minute_bars_estimate": full_lake_minutes // 3,
            "three_minute_bars": len(bars),
            "warmup_bars_before_window": warmup,
            "replay_input_window_start": replay_start.isoformat(),
        }
        for mode in ("closed", "forming"):
            result["modes"][f"{epic}:{mode}"] = replay(bars, alerts, mode, args.start, args.end)
    for mode_result in result["modes"].values():
        if isinstance(mode_result, Mapping):
            mode_result["largest_mismatch_cause"] = (
                Counter(
                    item.get("first_failing_gate")
                    for data in mode_result.get("by_epic", {}).values()
                    for item in data.get("unmatched", [])
                ).most_common(1)[0][0]
                if any(data.get("unmatched") for data in mode_result.get("by_epic", {}).values())
                else None
            )
            mode_result["proposed_fix_not_applied"] = (
                "Reconcile the recorded TradingView HTF/session inputs with the native port; "
                "no strategy or risk change was applied by this replay."
            )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, default=list) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"output": str(args.output), "alerts": len(alerts), "read_only": True}, sort_keys=True
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
