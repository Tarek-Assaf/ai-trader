#!/usr/bin/env python3
"""Export closed trades and refusal events without mutating a database.

The weekly review consumes retained trade rows, but those rows live in the
per-account PostgreSQL databases.  This command makes a bounded, repeatable
export for each account and explicitly reports unavailable sources instead of
silently treating an absent export as zero trades.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

REFUSAL_EVENTS = frozenset({"order_refused", "guardian_veto"})


def parse_time(value: str) -> datetime:
    """Parse an ISO-8601 UTC boundary."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def account_two_url(base: str) -> str:
    """Derive the worker database URL without exposing or changing credentials."""
    parts = urlsplit(base)
    database = parts.path.rsplit("/", 1)[-1] or "trader"
    if database == "trader":
        database = "trader_02"
    elif not database.endswith("_02"):
        database = f"{database}_02"
    return urlunsplit(parts._replace(path=f"/{database}"))


def _json_value(value: object) -> object:
    if isinstance(value, (datetime,)):
        return value.astimezone(UTC).isoformat()
    if isinstance(value, (dict, list, str, int, float, bool)) or value is None:
        return value
    return str(value)


def _trade_row(row: Any) -> dict[str, object]:
    """Keep stable diagnostic fields and avoid exporting full plan payloads."""
    fields = (
        "id",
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
    )
    return {field: _json_value(row.get(field)) for field in fields}


def _payload_is_refusal(event_type: str, payload: object) -> bool:
    if event_type in REFUSAL_EVENTS:
        return True
    if event_type != "risk.decision" or not isinstance(payload, dict):
        return False
    values = " ".join(
        str(payload.get(key, "")).lower() for key in ("decision", "outcome", "reason")
    )
    return any(word in values for word in ("refus", "veto", "reject", "pause"))


def read_account(url: str, label: str, since: datetime) -> dict[str, object]:
    """Read one account in a read-only transaction; the URL is never printed."""
    from sqlalchemy import create_engine, select

    from trader.core.db import tables

    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        retention = tables["trade_retention"]
        trade_rows = connection.execute(
            select(retention)
            .where(retention.c.closed_at >= since)
            .order_by(retention.c.closed_at, retention.c.deal_id)
        ).mappings()
        trades = [_trade_row(row) for row in trade_rows]

        audit = tables["audit_log"]
        refusal_rows = connection.execute(
            select(audit.c.created_at, audit.c.cycle_id, audit.c.event_type, audit.c.payload)
            .where(audit.c.created_at >= since)
            .where(audit.c.event_type.in_(tuple(REFUSAL_EVENTS | {"risk.decision"})))
            .order_by(audit.c.created_at, audit.c.sequence)
        ).mappings()
        refusals: list[dict[str, object]] = []
        for row in refusal_rows:
            raw = row.get("payload")
            try:
                payload = json.loads(raw) if isinstance(raw, str) else raw
            except (TypeError, ValueError):
                payload = {"unparsed": True}
            if not _payload_is_refusal(str(row["event_type"]), payload):
                continue
            refusals.append(
                {
                    "created_at": _json_value(row["created_at"]),
                    "cycle_id": _json_value(row.get("cycle_id")),
                    "event_type": str(row["event_type"]),
                    "payload": payload if isinstance(payload, dict) else {"value": payload},
                }
            )
    return {
        "label": label,
        "status": "ok",
        "closed_trades": trades,
        "refusals": refusals,
        "counts": {"closed_trades": len(trades), "refusals": len(refusals)},
    }


def _unavailable(label: str, reason: str) -> dict[str, object]:
    return {
        "label": label,
        "status": "unavailable",
        "reason": reason,
        "closed_trades": [],
        "refusals": [],
        "counts": {"closed_trades": None, "refusals": None},
    }


def write_exports(output_dir: Path, since: datetime, accounts: list[dict[str, object]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = datetime.now(UTC).isoformat()
    summary = {
        "schema_version": 1,
        "generated_at": generated,
        "since": since.isoformat(),
        "read_only": True,
        "accounts": accounts,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = [
        "# Closed-trade and refusal export",
        "",
        f"Generated: `{generated}`  ",
        f"Since: `{since.isoformat()}`  ",
        "Database access: read-only transaction; no trading or control state is written.",
        "",
        "| Account | Status | Closed trades | Refusals |",
        "|---|---|---:|---:|",
    ]
    for account in accounts:
        counts = account["counts"]
        lines.append(
            f"| {account['label']} | {account['status']} | {counts['closed_trades']} | "
            f"{counts['refusals']} |"
        )
        slug = str(account["label"]).lower().replace(" ", "_")
        (output_dir / f"{slug}.json").write_text(
            json.dumps(account, indent=2, sort_keys=True, default=str) + "\n"
        )
        if account["status"] == "unavailable":
            lines.append(f"  - unavailable reason: {account['reason']}")
    (output_dir / "summary.md").write_text("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--since", required=True, help="UTC ISO-8601 lower bound for closed_at/created_at"
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL"))
    parser.add_argument(
        "--account-02-database-url", default=os.environ.get("ACCOUNT_02_DATABASE_URL")
    )
    args = parser.parse_args()
    since = parse_time(args.since)
    base_url = args.database_url
    account_02_url = args.account_02_database_url or (
        account_two_url(base_url) if base_url else None
    )
    accounts: list[dict[str, object]] = []
    for label, url in (("Account 01", base_url), ("Account 02", account_02_url)):
        if not url:
            accounts.append(_unavailable(label, "database URL not provided"))
            continue
        try:
            accounts.append(read_account(url, label, since))
        except Exception as exc:  # noqa: BLE001 - export reports unavailable source, never a trading failure
            accounts.append(_unavailable(label, f"read failed: {type(exc).__name__}"))
    write_exports(args.output_dir, since, accounts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
