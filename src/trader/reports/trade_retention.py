"""Durable, additive retention for closed-trade analysis.

The append-only audit log remains authoritative.  This store is a derived join
written only after a broker result has been accepted into that log; failures
are intentionally non-blocking for result delivery.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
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

    def __init__(
        self,
        engine: Engine,
        *,
        account_id: str | None = None,
        account_label: str | None = None,
    ) -> None:
        self._engine = engine
        self._account_id = (
            account_id.strip() if isinstance(account_id, str) and account_id.strip() else None
        )
        self._account_label = (
            account_label.strip()
            if isinstance(account_label, str) and account_label.strip()
            else None
        )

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

    def _entry_rows(self) -> list[tuple[datetime, dict[str, Any]]]:
        """Read entry context once for the cycle/account join."""
        audit = tables["audit_log"]
        with self._engine.connect() as connection:
            rows = connection.execute(
                select(audit.c.created_at, audit.c.payload)
                .where(audit.c.event_type == "entry")
                .order_by(audit.c.sequence.desc())
                .limit(5000)
            ).all()
        entries: list[tuple[datetime, dict[str, Any]]] = []
        for created_at, raw in rows:
            try:
                payload = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(payload, Mapping):
                entries.append((created_at, dict(payload)))
        return entries

    def _entry_context(
        self, deal_id: str
    ) -> tuple[datetime | None, dict[str, Any], str | None, str | None, str | None]:
        """Return entry, account and cycle context without guessing missing values."""
        for created_at, entry in self._entry_rows():
            if str(entry.get("deal_id", "")) != deal_id:
                continue
            retained = entry.get("trade_retention")
            retained_map = retained if isinstance(retained, Mapping) else {}
            trade = retained_map.get("trade")
            trade_map = trade if isinstance(trade, Mapping) else {}
            cycle = trade_map.get("cycle_id") or entry.get("cycle_id")
            account_id = entry.get("account_id") or trade_map.get("account_id") or self._account_id
            account_label = (
                entry.get("account_label") or trade_map.get("account_label") or self._account_label
            )
            return (
                created_at,
                entry,
                str(cycle) if isinstance(cycle, str) and cycle else None,
                str(account_id) if isinstance(account_id, str) and account_id else None,
                str(account_label) if isinstance(account_label, str) and account_label else None,
            )
        return None, {}, None, self._account_id, self._account_label

    @staticmethod
    def _leg_count(
        trade: Mapping[str, Any], plan: Mapping[str, Any] | None, sibling_count: int
    ) -> int:
        for source in (trade, plan or {}):
            for key in ("leg_count", "legs", "expected_legs"):
                value = source.get(key)
                if value is None:
                    continue
                try:
                    count = int(value)
                except (TypeError, ValueError):
                    continue
                if count > 0:
                    return count
        return sibling_count if sibling_count > 1 else 1

    def _sibling_ids(
        self,
        entries: Sequence[tuple[datetime, dict[str, Any]]],
        cycle_id: str | None,
        account_id: str | None,
    ) -> list[str]:
        if not cycle_id:
            return []
        sibling_ids: set[str] = set()
        for _, entry in entries:
            retained = entry.get("trade_retention")
            retained_map = retained if isinstance(retained, Mapping) else {}
            trade = retained_map.get("trade")
            trade_map = trade if isinstance(trade, Mapping) else {}
            entry_cycle = trade_map.get("cycle_id") or entry.get("cycle_id")
            entry_account = entry.get("account_id") or trade_map.get("account_id") or account_id
            if entry_cycle != cycle_id or (account_id and entry_account != account_id):
                continue
            deal_id = entry.get("deal_id")
            if isinstance(deal_id, str) and deal_id:
                sibling_ids.add(deal_id)
        return sorted(sibling_ids)

    def _refresh_sibling_sets(
        self,
        cycle_id: str,
        account_id: str | None,
        expected: Sequence[str],
    ) -> None:
        """Update derived missing-sibling metadata without changing result events."""
        table = tables["trade_retention"]
        with self._engine.begin() as connection:
            rows = connection.execute(select(table.c.id, table.c.deal_id, table.c.lifecycle)).all()
            matching: list[tuple[str, str, dict[str, Any]]] = []
            for row_id, deal_id, raw_lifecycle in rows:
                lifecycle = raw_lifecycle if isinstance(raw_lifecycle, Mapping) else {}
                result = lifecycle.get("result")
                result_map = result if isinstance(result, Mapping) else {}
                if result_map.get("cycle_id") != cycle_id:
                    continue
                if account_id and result_map.get("account_id") != account_id:
                    continue
                matching.append((str(row_id), str(deal_id), dict(lifecycle)))
            observed = {deal_id for _, deal_id, _ in matching}
            missing = sorted(set(expected) - observed)
            # Keep a complete, cycle-level leg snapshot on every retained
            # result row.  A three-leg close can arrive as three broker
            # transactions at different times; rebuilding this list on each
            # result keeps earlier rows current without inventing close data
            # for a leg that has not arrived yet.
            by_deal: dict[str, dict[str, Any]] = {}
            for _, deal_id, lifecycle in matching:
                result = lifecycle.get("result")
                if not isinstance(result, Mapping):
                    continue
                by_deal[deal_id] = {
                    "deal_id": deal_id,
                    "transaction_reference": result.get("transaction_reference"),
                    "closed_at": result.get("closed_at"),
                    "close_price": result.get("close_price"),
                    "size": result.get("size"),
                    "reason": result.get("reason"),
                }
            sibling_legs = [
                by_deal.get(
                    deal_id,
                    {
                        "deal_id": deal_id,
                        "transaction_reference": None,
                        "closed_at": None,
                        "close_price": None,
                        "size": None,
                        "reason": None,
                    },
                )
                for deal_id in expected
            ]
            for row_id, _, lifecycle in matching:
                result = lifecycle.get("result")
                if not isinstance(result, Mapping):
                    continue
                updated_result = dict(result)
                updated_result["sibling_deal_ids"] = list(expected)
                updated_result["missing_sibling_deal_ids"] = missing
                updated_result["sibling_legs"] = sibling_legs
                lifecycle["result"] = updated_result
                connection.execute(
                    update(table).where(table.c.id == row_id).values(lifecycle=lifecycle)
                )

    def record_result(self, leg: Any, reason: str) -> None:
        """Persist derived retention data; missing context is retained as NULL."""
        entry_at, entry, cycle_id, account_id, account_label = self._entry_context(str(leg.deal_id))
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
            "htf_snapshot": retained_map.get("htf_snapshot"),
            "market_context": retained_map.get("market_context"),
        }
        candle_path = latest_path
        if candle_path is None:
            entry_path = retained_map.get("candle_path")
            candle_path = entry_path if isinstance(entry_path, list) and entry_path else None
        entries = self._entry_rows() if cycle_id else []
        sibling_deal_ids = self._sibling_ids(entries, cycle_id, account_id)
        leg_count = self._leg_count(trade_map, plan_map, len(sibling_deal_ids))
        join_status = "joined" if entry and cycle_id else "unknown_entry"
        result_payload = {
            "deal_id": str(leg.deal_id),
            "transaction_reference": str(leg.reference),
            "cycle_id": cycle_id,
            "account_id": account_id,
            "account_label": account_label,
            "join_status": join_status,
            "leg": trade_map.get("leg"),
            "leg_count": leg_count,
            "sibling_deal_ids": sibling_deal_ids,
            "missing_sibling_deal_ids": list(sibling_deal_ids),
            "sibling_legs": [
                {
                    "deal_id": deal_id,
                    "transaction_reference": None,
                    "closed_at": None,
                    "close_price": None,
                    "size": None,
                    "reason": None,
                }
                for deal_id in sibling_deal_ids
            ],
            "closed_at": leg.closed_at.isoformat(),
            "close_price": (
                None if getattr(leg, "close_price", None) is None else str(leg.close_price)
            ),
            "size": (None if getattr(leg, "size", None) is None else str(leg.size)),
            "activity_gap_seconds": getattr(leg, "activity_gap_seconds", None),
            "pnl": str(leg.pnl),
            "reason": reason,
        }
        lifecycle = {
            "entry": entry or None,
            "result": result_payload,
            "result_events": [result_payload],
        }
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
                select(table.c.id, table.c.lifecycle).where(table.c.deal_id == str(leg.deal_id))
            ).scalar_one_or_none()
            if existing is None:
                connection.execute(insert(table).values(id=str(uuid4()), **values))
            else:
                row_id, raw_lifecycle = existing
                prior = raw_lifecycle if isinstance(raw_lifecycle, Mapping) else {}
                events = prior.get("result_events")
                result_events = list(events) if isinstance(events, list) else []
                references = {
                    str(item.get("transaction_reference"))
                    for item in result_events
                    if isinstance(item, Mapping)
                }
                if str(leg.reference) not in references:
                    result_events.append(result_payload)
                lifecycle["result_events"] = result_events
                connection.execute(
                    update(table)
                    .where(table.c.id == row_id)
                    .values(**{**values, "lifecycle": lifecycle})
                )
        if cycle_id:
            self._refresh_sibling_sets(cycle_id, account_id, sibling_deal_ids)
