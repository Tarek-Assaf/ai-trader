"""Durable, additive retention for closed-trade analysis.

The append-only audit log remains authoritative.  This store is a derived join
written only after a broker result has been accepted into that log; failures
are intentionally non-blocking for result delivery.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import uuid4

from sqlalchemy import insert, select, update
from sqlalchemy.engine import Engine

from trader.core.db import tables

LOGGER = logging.getLogger(__name__)


def _decimal(value: object) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _datetime(value: object) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


class TradeRetentionStore:
    """Join one broker result to its immutable entry context and candle path."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _entry(self, deal_id: str) -> tuple[datetime, dict[str, Any]] | None:
        audit = tables["audit_log"]
        with self._engine.connect() as connection:
            rows = connection.execute(
                select(audit.c.created_at, audit.c.payload)
                .where(audit.c.event_type == "entry")
                .order_by(audit.c.sequence.desc())
                .limit(5000)
            ).all()
        for created_at, raw in rows:
            try:
                payload = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(payload, Mapping) and str(payload.get("deal_id", "")) == deal_id:
                return created_at, dict(payload)
        return None

    def _latest_candle_path(self, deal_id: str) -> list[object] | None:
        """Return the newest non-empty managed candle path for a deal, if any."""
        audit = tables["audit_log"]
        with self._engine.connect() as connection:
            rows = connection.execute(
                select(audit.c.payload)
                .where(audit.c.event_type != "entry")
                .order_by(audit.c.sequence.desc())
                .limit(5000)
            ).all()
        for (raw,) in rows:
            try:
                payload = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if not isinstance(payload, Mapping) or str(payload.get("deal_id", "")) != deal_id:
                continue
            retained = payload.get("trade_retention")
            if not isinstance(retained, Mapping):
                continue
            path = retained.get("candle_path")
            if isinstance(path, list) and path:
                return list(path)
        return None

    def record_result(self, leg: Any, reason: str) -> None:
        """Persist derived retention data; missing context is retained as NULL."""
        found = self._entry(str(leg.deal_id))
        entry_at, entry = found if found is not None else (None, {})
        retained = entry.get("trade_retention")
        retained_map = retained if isinstance(retained, Mapping) else {}
        latest_path = self._latest_candle_path(str(leg.deal_id))
        trade = retained_map.get("trade")
        trade_map = trade if isinstance(trade, Mapping) else {}
        plan = trade_map.get("plan")
        plan_map = plan if isinstance(plan, Mapping) else None
        snapshot = {
            "signal_bar": retained_map.get("signal_bar"),
            "indicators": retained_map.get("indicators", {}),
        }
        candle_path = latest_path
        if candle_path is None:
            entry_path = retained_map.get("candle_path")
            candle_path = entry_path if isinstance(entry_path, list) and entry_path else None
        result_payload = {
            "deal_id": str(leg.deal_id),
            "closed_at": leg.closed_at.isoformat(),
            "close_price": (
                None if getattr(leg, "close_price", None) is None else str(leg.close_price)
            ),
            "size": (None if getattr(leg, "size", None) is None else str(leg.size)),
            "activity_gap_seconds": getattr(leg, "activity_gap_seconds", None),
            "pnl": str(leg.pnl),
            "reason": reason,
        }
        lifecycle = {"entry": entry or None, "result": result_payload}
        values: dict[str, object] = {
            "created_at": datetime.now(UTC),
            "cycle_id": trade_map.get("cycle_id") or entry.get("cycle_id"),
            "deal_id": str(leg.deal_id),
            "epic": str(leg.epic),
            "direction": plan_map.get("direction") if plan_map else None,
            "leg": trade_map.get("leg"),
            "entry_at": entry_at,
            "closed_at": leg.closed_at,
            "entry_price": _decimal(trade_map.get("fill_price") or (plan_map or {}).get("entry")),
            "close_price": _decimal(getattr(leg, "close_price", None)),
            "size": _decimal(getattr(leg, "size", None)),
            "pnl": leg.pnl,
            "close_reason": reason or None,
            "plan": plan_map,
            "entry_snapshot": snapshot,
            "candle_path": candle_path,
            "lifecycle": lifecycle,
        }
        table = tables["trade_retention"]
        with self._engine.begin() as connection:
            existing = connection.execute(
                select(table.c.id).where(table.c.deal_id == str(leg.deal_id))
            ).scalar_one_or_none()
            if existing is None:
                connection.execute(insert(table).values(id=str(uuid4()), **values))
            else:
                connection.execute(update(table).where(table.c.id == existing).values(**values))
