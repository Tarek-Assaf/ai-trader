#!/usr/bin/env python3
"""Read-only replay of Tai native signals against recorded TradingView alerts.

The script deliberately has no broker, order, control, risk, or lease imports.  It
reads either a JSONL export of append-only ``audit_log`` rows or a database through
SQLAlchemy, records complete Capital.com lake metadata, and replays a bounded
pre-window warm-up for both higher-timeframe modes.  A JSONL export is preferred
for an offline review because it makes the exact input auditable and keeps
credentials out of the report.

Timing: a bar is stamped with its *open* time and an alert arrives just after the bar
closes, so the signal bar of an alert received at 18:09:02 is the 18:06 bar.  A native
signal matches when it is on that bar or one bar either side.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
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
    from trader.execution.brokers.base import Direction
    from trader.experiments.tai_wiring import (
        REFRESH_BARS,
        SWING_LOOKBACK,
        TaiMinuteBar,
        TaiSignalProvider,
        ThreeMinuteBarBuilder,
        _features,
    )
except ModuleNotFoundError:  # pragma: no cover - direct invocation from repo root
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from trader.execution.brokers.base import Direction
    from trader.experiments.tai_wiring import (
        REFRESH_BARS,
        SWING_LOOKBACK,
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
BAR = timedelta(minutes=3)
# One journal row per alert the runner saw.  "entry" rows are order legs (up to three per
# alert and account), not alerts, and must not be counted.
ALERT_EVENTS = frozenset(
    (
        "external_signal",
        "duplicate_external_signal",
        "external_signal_blocked",
        "tradingview_alert",
    )
)


@dataclass(frozen=True, slots=True)
class Alert:
    account: str
    at: datetime
    epic: str
    direction: str
    cycle_id: str | None
    bar_close: str | None

    @property
    def signal_bar(self) -> datetime:
        """Open time of the last 3-minute bar that had closed when the alert arrived."""
        stamp = self.at.replace(second=0, microsecond=0)
        return stamp - timedelta(minutes=stamp.minute % 3) - BAR


@dataclass(frozen=True, slots=True)
class BarState:
    """The virtual trade chain as it stood before one bar was processed."""

    in_trade: str | None
    refresh_ready: bool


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


def parse_alert_rows(
    rows: Iterable[Mapping[str, Any]],
    start: datetime,
    end: datetime | None,
    account: str = "unknown",
) -> tuple[Alert, ...]:
    """Keep the recorded alert rows inside the window; never create an alert."""
    result: list[Alert] = []
    for line_number, row in enumerate(rows, 1):
        try:
            payload = _payload(row)
            at = parse_time(row.get("created_at", payload.get("alert_time")))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid alert row {line_number}: {exc}") from exc
        if at < start or (end is not None and at > end):
            continue
        event_type = str(row.get("event_type", payload.get("event", "external_signal")))
        if event_type not in ALERT_EVENTS:
            continue
        direction = _normalise_direction(payload.get("direction", row.get("direction")))
        epic = _normalise_epic(payload.get("epic", row.get("epic")))
        if direction not in {"BUY", "SELL"} or not epic:
            continue
        cycle_id = row.get("cycle_id", payload.get("cycle_id"))
        bar_close = payload.get("bar_close")
        result.append(
            Alert(
                str(row.get("account") or payload.get("account") or account),
                at,
                epic,
                direction,
                str(cycle_id) if cycle_id else None,
                str(bar_close) if bar_close is not None else None,
            )
        )
    return tuple(sorted(result, key=lambda item: item.at))


def load_alerts(path: Path, start: datetime, end: datetime | None) -> tuple[Alert, ...]:
    """Load a JSONL export of audit rows."""
    rows: list[Mapping[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid alert row {line_number}: {exc}") from exc
    return parse_alert_rows(rows, start, end)


def load_alerts_from_db(
    url: str, start: datetime, end: datetime | None, account: str = "unknown"
) -> tuple[Alert, ...]:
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
    return parse_alert_rows(exported, start, end, account)


def distinct_alerts(rows: Iterable[Alert]) -> tuple[Alert, ...]:
    """One alert per market, direction and signal bar, whichever accounts recorded it."""
    grouped: dict[tuple[str, str, datetime], list[Alert]] = defaultdict(list)
    for item in sorted(rows, key=lambda alert: alert.at):
        grouped[(item.epic, item.direction, item.signal_bar)].append(item)
    return tuple(
        sorted(
            (
                replace(
                    members[0], account=",".join(sorted({member.account for member in members}))
                )
                for members in grouped.values()
            ),
            key=lambda alert: alert.at,
        )
    )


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
    features: Mapping[str, Sequence[Any]],
    state: BarState,
) -> dict[str, object]:
    """Everything the gates read on the signal bar, for the alert's own direction."""
    bar = bars[index]
    buy = direction == "BUY"
    values: dict[str, object] = {
        "bar_at": bar.at.isoformat(),
        "bar_close": _json_value(bar.close),
        "direction": direction,
    }
    for name in ("ha_open", "ha_close", "ema", "adx", "plus_di", "minus_di", "atr", "vwap"):
        values[name] = _json_value(features[name][index])
    for name in ("ha_open", "ha_close"):
        values[f"previous_{name}"] = features[name][index - 1] if index else None
    atr, vwap = features["atr"][index], features["vwap"][index]
    close = float(bar.close)
    values["vwap_distance_atr"] = abs(close - vwap) / atr if atr and vwap is not None else None
    stop = risk_atr = None
    if atr and index >= SWING_LOOKBACK:
        previous = bars[index - SWING_LOOKBACK : index]
        stop = (
            min(float(item.low) for item in previous) - atr * 0.20
            if buy
            else max(float(item.high) for item in previous) + atr * 0.20
        )
        risk_atr = (close - stop if buy else stop - close) / atr
    values["structure_stop"] = stop
    values["risk_atr"] = risk_atr
    values["ha_cross"] = bool(features["buy" if buy else "sell"][index])
    values["refresh_ready"] = state.refresh_ready
    values["chain_in_trade"] = state.in_trade
    return values


def first_failing_gate(
    bars: Sequence[Any],
    index: int,
    direction: str,
    features: Mapping[str, Sequence[Any]],
    state: BarState,
    minimum_history: int,
) -> str:
    """Why the port did not enter in the alert's direction on this bar (port gate order)."""
    if index + 1 < minimum_history:
        return "warmup"
    if features["ema"][index] is None:
        return "ema200"
    if any(features[name][index] is None for name in ("adx", "plus_di", "minus_di")):
        return "adx"
    atr = features["atr"][index]
    if atr is None or features["vwap"][index] is None or atr <= 0:
        return "vwap_distance"
    cross = features["buy" if direction == "BUY" else "sell"][index]
    if not cross and not state.refresh_ready:
        return "ha_cross"
    _signal, gate = TaiSignalProvider._candidate(bars, features, index, Direction(direction))
    if gate is not None:
        return gate
    if state.in_trade is not None:
        return "chain_in_trade"
    # Every gate passes, yet no unused native signal is left for this alert.
    return "native_signal_elsewhere"


def match_alerts(
    alerts: Sequence[Alert], native: Sequence[Mapping[str, object]]
) -> tuple[dict[int, int], set[int]]:
    """Pair alerts with native signals one to one: the signal bar first, then +-1 bar."""
    pairs: dict[int, int] = {}
    used: set[int] = set()
    for offsets in ((0,), (-1, 1)):
        for alert_index, alert in enumerate(alerts):
            if alert_index in pairs:
                continue
            for offset in offsets:
                wanted = alert.signal_bar + offset * BAR
                found = next(
                    (
                        number
                        for number, item in enumerate(native)
                        if number not in used
                        and item["direction"] == alert.direction
                        and parse_time(item["at"]) == wanted
                    ),
                    None,
                )
                if found is not None:
                    pairs[alert_index] = found
                    used.add(found)
                    break
    return pairs, used


def replay(
    bars: Sequence[Any],
    alerts: Sequence[Alert],
    mode: str,
    start: datetime,
    end: datetime | None,
    *,
    minimum_history: int = 300,
) -> dict[str, object]:
    """Replay one market and compare it with the distinct alerts of that market."""
    # ``TaiSignalProvider.__call__`` recomputes the complete feature series on every bar,
    # which is O(n^2) here.  The features only look backwards, so computing them once and
    # advancing the provider's virtual trade chain bar by bar gives the same signals.
    bars = tuple(bars)
    features = _features(bars, ha_mode=mode)
    provider = TaiSignalProvider(minimum_history=minimum_history, ha_mode=mode)
    native: list[dict[str, object]] = []
    states: list[BarState] = []
    for index, bar in enumerate(bars):
        exit_index = provider._chain_last_exit_index
        trade = provider._chain_trade
        states.append(
            BarState(
                trade.direction.value if trade is not None else None,
                exit_index is not None and index - exit_index >= REFRESH_BARS,
            )
        )
        # Like the runtime, the chain also runs over the warm-up bars.
        signal, _gate = provider._step_chain(bars, features, index)
        if (
            signal is not None
            and index + 1 >= minimum_history
            and bar.at >= start - BAR
            and (end is None or bar.at <= end)
        ):
            native.append(
                {
                    "at": bar.at.isoformat(),
                    "epic": _normalise_epic(bar.epic),
                    "direction": signal.direction.value,
                    "entry": _json_value(signal.entry),
                    "stop": _json_value(signal.stop),
                }
            )
    positions = {bar.at: index for index, bar in enumerate(bars)}
    by_epic: dict[str, object] = {}
    for epic in sorted({_normalise_epic(bar.epic) for bar in bars}):
        epic_alerts = [alert for alert in alerts if alert.epic == epic]
        candidates = [item for item in native if item["epic"] == epic]
        pairs, used = match_alerts(epic_alerts, candidates)
        matched: list[dict[str, object]] = []
        unmatched: list[dict[str, object]] = []
        for number, alert in enumerate(epic_alerts):
            row: dict[str, object] = {
                "accounts": alert.account,
                "at": alert.at.isoformat(),
                "signal_bar": alert.signal_bar.isoformat(),
                "direction": alert.direction,
                "cycle_id": alert.cycle_id,
            }
            if number in pairs:
                item = candidates[pairs[number]]
                offset = int((parse_time(item["at"]) - alert.signal_bar) / BAR)
                matched.append({**row, "native": item, "bar_offset": offset})
                continue
            index = positions.get(alert.signal_bar)
            if index is None:
                # Never borrow another bar: a later one did not exist when the alert came.
                unmatched.append({**row, "first_failing_gate": "no_replay_bar", "gate_inputs": {}})
                continue
            unmatched.append(
                {
                    **row,
                    "first_failing_gate": first_failing_gate(
                        bars, index, alert.direction, features, states[index], minimum_history
                    ),
                    "gate_inputs": gate_inputs(
                        bars, index, alert.direction, features, states[index]
                    ),
                }
            )
        by_epic[epic] = {
            "alerts": len(epic_alerts),
            "matched": len(matched),
            "matched_on_signal_bar": sum(item["bar_offset"] == 0 for item in matched),
            "matches": matched,
            "unmatched": unmatched,
            "mismatch_causes": dict(
                Counter(str(item["first_failing_gate"]) for item in unmatched).most_common()
            ),
            "native_signals_without_alert": [
                item for number, item in enumerate(candidates) if number not in used
            ],
        }
    return {"mode": mode, "native_signals": native, "by_epic": by_epic}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake-root", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--alerts-jsonl", type=Path)
    source.add_argument(
        "--db-url",
        action="append",
        help="read-only SQLAlchemy URL, once per account database; never printed",
    )
    parser.add_argument("--start", type=parse_time, default=DEFAULT_START)
    parser.add_argument("--end", type=parse_time)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.alerts_jsonl:
        rows = load_alerts(args.alerts_jsonl, args.start, args.end)
    else:
        rows = tuple(
            alert
            for number, url in enumerate(args.db_url, 1)
            for alert in load_alerts_from_db(url, args.start, args.end, f"database-{number}")
        )
    alerts = distinct_alerts(rows)
    result: dict[str, object] = {
        "task": "T-279",
        "read_only": True,
        "alerts_since": args.start.isoformat(),
        "alert_rows": len(rows),
        "alert_count": len(alerts),
        "alert_accounts": Counter(alert.account for alert in rows),
        "coverage_note": (
            "Alerts refused by a pause or kill before T-293 left no journal row and are "
            "not in this count."
        ),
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
        causes = Counter()
        for data in mode_result["by_epic"].values():
            causes.update(data["mismatch_causes"])
        mode_result["largest_mismatch_cause"] = causes.most_common(1)[0][0] if causes else None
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
