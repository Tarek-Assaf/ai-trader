"""Closed-trade results read from Capital.com and kept in the bot's own audit log.

Capital.com's ``history/transactions`` reports every closed trade (or part of one) with its
real profit or loss in the ``size`` field of a "Trade closed" line, keyed by ``dealId``.  The
bot stores each line once (keyed by its ``reference``) as a ``trade_result`` audit event, so
``/trades``, ``/pnl`` and the reports can show real results and restarts never repeat a message.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.engine import Engine

from trader.core.audit import AuditEvent
from trader.core.db import tables

LOGGER = logging.getLogger(__name__)
RIYADH = ZoneInfo("Asia/Riyadh")
RESULT_EVENT = "trade_result"
FRESH_ALERT_SECONDS = 20 * 60
LOOKBACK_HOURS = 12
# Ask for history that ended a little ago: Capital.com answers error.invalid.daterange when
# the window ends even a moment after its own clock, which the VM clock sometimes does.
END_MARGIN_SECONDS = 15
_SOURCES = {
    "SL": "stop loss",
    "TP": "take profit",
    "USER": "closed by the bot or by you",
    "SYSTEM": "closed by Capital.com",
    "CLOSE_OUT": "closed out by Capital.com",
    "DEALER": "closed by Capital.com",
}


@dataclass(frozen=True, slots=True)
class ClosedLeg:
    """One "Trade closed" line: all or part of a position, with its real result."""

    reference: str
    deal_id: str
    closed_at: datetime
    epic: str
    pnl: Decimal
    currency: str
    # Capital.com's transaction rows carry realized P&L in ``size``.  The
    # corresponding activity row carries the executed close level and
    # quantity; these are filled by ClosedTradeSync when available.
    close_price: Decimal | None = None
    size: Decimal | None = None
    # Absolute gap between the broker activity timestamp and the transaction close.
    # This is diagnostic retention metadata only; it never affects broker handling.
    activity_gap_seconds: float | None = None


def parse_transactions(rows: Sequence[Mapping[str, Any]]) -> list[ClosedLeg]:
    """Closed-trade lines from ``history/transactions``; anything unreadable is skipped."""
    legs: list[ClosedLeg] = []
    for row in rows:
        if not isinstance(row, Mapping) or str(row.get("transactionType", "")).upper() != "TRADE":
            continue
        if "closed" not in str(row.get("note", "")).lower():
            continue
        try:
            legs.append(
                ClosedLeg(
                    reference=str(row["reference"]),
                    deal_id=str(row["dealId"]),
                    closed_at=datetime.fromisoformat(str(row["dateUtc"])).replace(tzinfo=UTC),
                    epic=str(row.get("instrumentName", "")),
                    pnl=Decimal(str(row["size"])),
                    currency=str(row.get("currency", "USD")),
                )
            )
        except (KeyError, ValueError, InvalidOperation):
            continue
    return legs


def closing_reason(leg: ClosedLeg, activities: Sequence[Mapping[str, Any]]) -> str:
    """Why the position closed, from the nearest activity line for the same deal."""
    best: tuple[float, str] | None = None
    for item in activities:
        if not isinstance(item, Mapping) or str(item.get("dealId", "")) != leg.deal_id:
            continue
        try:
            when = datetime.fromisoformat(str(item["dateUTC"])).replace(tzinfo=UTC)
        except (KeyError, ValueError):
            continue
        gap = abs((when - leg.closed_at).total_seconds())
        if gap <= 120 and (best is None or gap < best[0]):
            best = (gap, str(item.get("source", "")).upper())
    if best is None or not best[1]:
        return ""
    return _SOURCES.get(best[1], best[1].lower())


def _activity_match(
    leg: ClosedLeg, activities: Sequence[Mapping[str, Any]], max_gap_seconds: float
) -> tuple[Mapping[str, Any], float] | None:
    """Return the nearest activity row and timestamp gap for a closed deal."""
    best: tuple[float, Mapping[str, Any]] | None = None
    for item in activities:
        if not isinstance(item, Mapping) or str(item.get("dealId", "")) != leg.deal_id:
            continue
        raw_time = item.get("dateUTC", item.get("dateUtc", item.get("timestamp")))
        try:
            when = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        gap = abs((when.astimezone(UTC) - leg.closed_at.astimezone(UTC)).total_seconds())
        if gap <= max_gap_seconds and (best is None or gap < best[0]):
            best = (gap, item)
    return None if best is None else (best[1], best[0])


def _activity_for_leg(
    leg: ClosedLeg, activities: Sequence[Mapping[str, Any]]
) -> Mapping[str, Any] | None:
    """Return the nearest activity row for a closed deal within two minutes."""
    match = _activity_match(leg, activities, 120)
    return None if match is None else match[0]


def _decimal_field(row: Mapping[str, Any], *names: str) -> Decimal | None:
    candidates: list[Mapping[str, Any]] = [row]
    details = row.get("details")
    if isinstance(details, Mapping):
        candidates.append(details)
    for candidate in candidates:
        for name in names:
            value = candidate.get(name)
            if value in (None, ""):
                continue
            try:
                parsed = Decimal(str(value))
            except (InvalidOperation, TypeError, ValueError):
                continue
            if parsed.is_finite():
                return parsed
    return None


def money(value: Decimal, currency: str = "USD") -> str:
    sign = "-" if value < 0 else "+"
    symbol = "$" if currency.upper() == "USD" else f"{currency} "
    return f"{sign}{symbol}{abs(value):.2f}"


class TradeLedger:
    """Reads and writes ``trade_result`` events (and the entry events they pair with)."""

    def __init__(self, engine: Engine, writer: Any, retention_store: Any | None = None) -> None:
        self._engine = engine
        self._writer = writer
        self._retention_store = retention_store
        # Closed-trade polling runs in the bounded background thread before
        # handing metadata to Telegram. Cache the entry index after its first
        # lookup so result delivery never repeats a 1,000-row audit scan.
        self._cycle_by_deal: dict[str, str] | None = None

    def _events(self, event_type: str, limit: int = 1000) -> list[tuple[datetime, dict[str, Any]]]:
        table = tables["audit_log"]
        with self._engine.connect() as connection:
            records = connection.execute(
                select(table.c.created_at, table.c.payload)
                .where(table.c.event_type == event_type)
                .order_by(table.c.sequence.desc())
                .limit(limit)
            ).all()
        result: list[tuple[datetime, dict[str, Any]]] = []
        for created, raw in records:
            try:
                payload = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(payload, dict):
                result.append((created, payload))
        return result

    def known_references(self) -> set[str]:
        return {str(p.get("reference")) for _, p in self._events(RESULT_EVENT)}

    def one_r_values(self) -> dict[str, Decimal]:
        """Dollar value of 1R per deal, from the entry events."""
        values: dict[str, Decimal] = {}
        for _, payload in self._events("entry"):
            deal, one_r = payload.get("deal_id"), payload.get("one_r_value")
            if deal and one_r not in (None, ""):
                try:
                    values[str(deal)] = Decimal(str(one_r))
                except InvalidOperation:
                    continue
        return values

    def cycle_id_for_deals(self, deal_ids: Sequence[str]) -> str | None:
        """Return the originating cycle for any known entry deal id."""
        wanted = {str(item) for item in deal_ids if str(item)}
        if not wanted:
            return None
        for attempt in range(2):
            if self._cycle_by_deal is None or attempt:
                # Build on first use, and rebuild once on a miss so entries
                # written after the first lookup are still found.
                index: dict[str, str] = {}
                for _, payload in self._events("entry"):
                    deal_id = str(payload.get("deal_id", ""))
                    cycle = payload.get("cycle_id")
                    if deal_id and isinstance(cycle, str) and cycle:
                        index[deal_id] = cycle
                self._cycle_by_deal = index
            for deal_id in wanted:
                cycle = self._cycle_by_deal.get(deal_id)
                if cycle:
                    return cycle
        return None

    def record(self, leg: ClosedLeg, reason: str) -> None:
        self._writer.append(
            AuditEvent(
                RESULT_EVENT,
                {
                    "event": RESULT_EVENT,
                    "reference": leg.reference,
                    "deal_id": leg.deal_id,
                    "closed_at": leg.closed_at.isoformat(),
                    "epic": leg.epic,
                    "pnl": str(leg.pnl),
                    "currency": leg.currency,
                    "reason": reason,
                },
            )
        )
        if self._retention_store is not None:
            try:
                self._retention_store.record_result(leg, reason)
            except Exception:  # noqa: BLE001 - reporting must not block broker results
                LOGGER.warning("trade retention write failed", exc_info=True)

    def results_since(self, start: datetime) -> list[dict[str, Any]]:
        """Stored results closed at or after ``start`` (UTC), oldest first."""
        out: list[dict[str, Any]] = []
        for _, payload in reversed(self._events(RESULT_EVENT)):
            try:
                closed = datetime.fromisoformat(str(payload["closed_at"]))
                pnl = Decimal(str(payload["pnl"]))
            except (KeyError, ValueError, InvalidOperation):
                continue
            if closed >= start:
                out.append({**payload, "closed_dt": closed, "pnl_dec": pnl})
        return out

    def r_multiples(self, start: datetime) -> tuple[Any, ...]:
        """One TradeRMultiple per deal closed since ``start`` (partials are summed)."""
        from trader.execution.pnl import TradeRMultiple

        one_r = self.one_r_values()
        totals: dict[str, Decimal] = {}
        for item in self.results_since(start):
            deal = str(item.get("deal_id"))
            totals[deal] = totals.get(deal, Decimal(0)) + item["pnl_dec"]
        built = []
        for deal, total in totals.items():
            risk = one_r.get(deal, Decimal(0))
            built.append(TradeRMultiple(deal, total, risk, total / risk if risk else Decimal(0)))
        return tuple(built)

    def day_total(self, start: datetime) -> Decimal:
        return sum((item["pnl_dec"] for item in self.results_since(start)), Decimal(0))


def result_text(
    leg: ClosedLeg,
    reason: str,
    day_total: Decimal,
    *,
    account_label: str | None = None,
) -> str:
    when = leg.closed_at.astimezone(RIYADH).strftime("%d %b %H:%M") + " (Riyadh)"
    verdict = "WIN" if leg.pnl > 0 else "LOSS" if leg.pnl < 0 else "FLAT"
    lines = ([f"Account: {account_label}"] if account_label else []) + [
        f"RESULT {leg.epic}: {verdict} {money(leg.pnl, leg.currency)}",
        f"Time: {when}",
        f"Deal: {leg.deal_id}",
        "P&L source: Capital.com broker history (realized)",
    ]
    if reason:
        lines.append(f"Closed by: {reason}")
    lines += ["", f"Today so far: {money(day_total, leg.currency)}"]
    return "\n".join(lines)


def result_summary_text(
    legs: Sequence[ClosedLeg],
    reason: str,
    day_total: Decimal,
    *,
    account_label: str | None = None,
    leg_reasons: Sequence[str] | None = None,
) -> str:
    """Render one result for all broker legs belonging to one logical trade."""
    if not legs:
        raise ValueError("result summary requires at least one leg")
    first = legs[0]
    total = sum((leg.pnl for leg in legs), Decimal("0"))
    summary = replace(first, pnl=total)
    text = result_text(summary, reason, day_total, account_label=account_label)
    if len(legs) == 1:
        return text
    lines = text.splitlines()
    lines.insert(2, f"Closed legs: {len(legs)}")
    if leg_reasons is not None and len(leg_reasons) == len(legs):
        breakdown = [
            f"- {money(leg.pnl, leg.currency)} ({leg_reason or 'broker event'})"
            for leg, leg_reason in zip(legs, leg_reasons, strict=True)
        ]
        lines.insert(3, "Breakdown:\n" + "\n".join(breakdown))
    return "\n".join(lines)


class ClosedTradeSync:
    """Poll Capital.com for new closed-trade lines; store them and tell the owner once."""

    def __init__(
        self,
        client: Any,
        ledger: TradeLedger,
        alert: Callable[[str], None],
        *,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        account_label: str = "01 Main Account",
        alert_metadata: Callable[[str, Mapping[str, object]], None] | None = None,
    ) -> None:
        self._client = client
        self._ledger = ledger
        self._alert = alert
        self._now = now
        self._account_label = account_label.strip() or "01 Main Account"
        self._alert_metadata = alert_metadata

    def poll(self) -> int:
        end = self._now() - timedelta(seconds=END_MARGIN_SECONDS)
        start = end - timedelta(hours=LOOKBACK_HOURS)
        stamp = self._client._timestamp
        payload = self._client._request_trading(
            "GET",
            "history/transactions",
            params={"from": stamp(start), "to": stamp(end), "type": "TRADE"},
            history=True,
        )
        rows = payload.get("transactions", []) if isinstance(payload, Mapping) else payload
        legs = parse_transactions(rows if isinstance(rows, list) else [])
        known = self._ledger.known_references()
        new = sorted(
            (leg for leg in legs if leg.reference not in known), key=lambda item: item.closed_at
        )
        if not new:
            return 0
        # Activity is diagnostic enrichment only.  Request the full one-day window so
        # a delayed broker row can still be matched without blocking result delivery.
        activity_start = end - timedelta(days=1)
        try:
            activities = self._client.get_activity(activity_start, end)
        except Exception:  # noqa: BLE001 - the reason is a nice-to-have
            LOGGER.warning("closed-trade reasons unavailable", exc_info=True)
            activities = []
        day_start = (
            end.astimezone(RIYADH).replace(hour=0, minute=0, second=0, microsecond=0)
        ).astimezone(UTC)
        enriched: list[tuple[ClosedLeg, str]] = []
        for leg in new:
            reason = closing_reason(leg, activities)
            match = _activity_match(leg, activities, 120)
            if match is None:
                # Capital.com may deliver activity after the transaction line.  A
                # same-deal row within one day is safe to use for enrichment, but
                # retain the gap so reports can distinguish a delayed match.
                match = _activity_match(leg, activities, 24 * 60 * 60)
            if match is not None:
                activity, gap_seconds = match
                leg = replace(
                    leg,
                    close_price=leg.close_price
                    or _decimal_field(activity, "level", "closePrice", "close_price"),
                    size=leg.size or _decimal_field(activity, "size", "dealSize", "quantity"),
                    activity_gap_seconds=gap_seconds,
                )
            enriched.append((leg, reason))
            self._ledger.record(leg, reason)
        # Capital.com returns each three-leg close as a separate transaction.  Keep
        # those rows in the ledger, but send one owner-facing result per logical
        # close rather than a stream of misleading per-leg alerts.  Cleanup and
        # original-stop transactions can have different activity reasons, so the
        # reason is rendered in the breakdown instead of splitting the alert.
        batches: list[list[tuple[ClosedLeg, str]]] = []
        for leg, reason in enriched:
            if (
                batches
                and batches[-1][0][0].epic == leg.epic
                and batches[-1][0][0].currency == leg.currency
                and len(batches[-1]) < 3
                and (leg.closed_at - batches[-1][-1][0].closed_at).total_seconds() <= 5
            ):
                batches[-1].append((leg, reason))
            else:
                batches.append([(leg, reason)])
        day_total = self._ledger.day_total(day_start)
        for batch in batches:
            batch_legs = [leg for leg, _reason in batch]
            distinct_reasons = {item[1] for item in batch if item[1]}
            batch_reason = (
                next(iter(distinct_reasons))
                if len(distinct_reasons) == 1
                else "multiple broker events"
            )
            if all(
                (end - leg.closed_at).total_seconds() <= FRESH_ALERT_SECONDS for leg in batch_legs
            ):
                result_message = result_summary_text(
                    batch_legs,
                    batch_reason,
                    day_total,
                    account_label=self._account_label,
                    leg_reasons=[item[1] for item in batch],
                )
                metadata = {
                    "deal_ids": tuple(leg.deal_id for leg in batch_legs),
                    "cycle_id": self._ledger.cycle_id_for_deals(
                        tuple(leg.deal_id for leg in batch_legs)
                    ),
                    # Carry the broker-derived close evidence alongside the
                    # rendered message.  Telegram delivery audit rows must be
                    # useful after log rotation, without parsing/redacting the
                    # owner-facing text later.
                    "close_reason": batch_reason,
                    "leg_reasons": tuple(item[1] for item in batch),
                    "closed_at_utc": max(leg.closed_at for leg in batch_legs).isoformat(),
                }
                if self._alert_metadata is not None:
                    self._alert_metadata(result_message, metadata)
                else:
                    self._alert(result_message)
        return len(new)
