"""Runtime view of the Capital.com demo broker.

The runtime (order manager, Guardian context, loss guard, reconciler) reads a flat account
mapping and a few extra methods. :class:`CapitalComBroker` returns Capital.com's raw
payload, so this wrapper normalizes it with the owner-verified account mapping (V-178)
and delegates everything else, including the netting-based partial close.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from threading import RLock
from typing import Any

from trader.execution.brokers.base import (
    BrokerError,
    OrderReceipt,
    OrderRequest,
    Position,
)
from trader.execution.brokers.capital_com import CapitalComBroker
from trader.execution.reconciliation import (
    CapitalAccountFieldMap,
    normalize_capital_account_snapshot,
)


class CapitalRuntimeBroker:
    """Demo-only broker with the flat account view the runtime expects."""

    # Delegate the Capital.com exact-snapshot recovery capability to the order
    # manager; generic broker adapters remain manual-reconciliation only.
    auto_recover_exact_unresolved = True

    def __init__(
        self,
        client: Any,
        fields: CapitalAccountFieldMap,
        *,
        contract_size: Callable[[str], Decimal],
    ) -> None:
        fields.require_verified()
        self._client = client
        self._fields = fields
        self._contract_size = contract_size
        self._broker = CapitalComBroker(client, enable_demo_orders=True)
        self._cash_flow_lock = RLock()
        self._cash_flow_records: dict[str, tuple[datetime, Decimal]] = {}
        self._cash_flow_cursor: datetime | None = None
        self._cash_flow_last_query_at: datetime | None = None
        self._cash_flow_overlap = timedelta(minutes=5)
        self._cash_flow_throttle = timedelta(seconds=1)

    def get_account(self) -> Mapping[str, object]:
        response = self._client.account_info()
        accounts = response.get("accounts") if isinstance(response, Mapping) else None
        if not isinstance(accounts, list):
            raise BrokerError("Capital.com account list is unavailable")
        usable = [row for row in accounts if isinstance(row, Mapping) and row.get("accountId")]
        if len(usable) != 1:
            preferred = [row for row in usable if row.get("preferred") is True]
            if len(preferred) != 1:
                raise BrokerError("the active Capital.com account is ambiguous")
            usable = preferred
        account_id = str(usable[0]["accountId"])
        notional = sum(
            (
                abs(position.level * position.size * self._contract_size(position.epic))
                for position in self._broker.get_positions()
            ),
            start=Decimal("0"),
        )
        try:
            snapshot = normalize_capital_account_snapshot(
                response,
                account_id=account_id,
                fields=self._fields,
                notional_exposure=notional,
                reread=self._client.account_info,
            )
        except ValueError as exc:
            raise BrokerError(f"Capital.com account figures unavailable: {exc}") from None
        return {
            "balance": snapshot.cash,
            "equity": snapshot.equity,
            "profitLoss": snapshot.profit_loss,
            "available": snapshot.available,
            "currency": snapshot.currency,
            "margin_used": snapshot.margin_used,
            "notional_exposure": snapshot.notional_exposure,
        }

    def get_positions(self) -> Sequence[Position]:
        return self._broker.get_positions()

    def get_open_orders(self) -> Sequence[Mapping[str, object]]:
        return self._broker.get_open_orders()

    def get_working_orders(self) -> Sequence[Mapping[str, object]]:
        return self._broker.get_working_orders()

    def get_market_details(self, epic: str) -> Mapping[str, object]:
        return self._broker.get_market_details(epic)

    def get_activity(self, start: datetime, end: datetime) -> Sequence[Mapping[str, object]]:
        return self._broker.get_activity(start, end)

    def get_non_trading_cash_flow(self, start: datetime, end: datetime) -> Decimal:
        """Return deposits minus withdrawals in a bounded broker interval.

        Trade transactions are deliberately excluded: closed-trade P&L comes from
        ``TradeLedger``.  A client without the transaction endpoint reports no
        cash flow rather than inferring it from a changing balance.  Capital.com
        accepts at most one day per request, so long gaps are fetched in bounded
        windows.  A short overlap and reference-keyed cache make late postings
        visible without double-counting them on the next five-second P&L check.
        """
        getter = getattr(self._client, "get_transactions", None)
        if not callable(getter):
            return Decimal("0")
        if not isinstance(start, datetime) or not isinstance(end, datetime):
            raise BrokerError("Capital.com cash-flow timestamps are unavailable")
        if start.tzinfo is None or end.tzinfo is None:
            raise BrokerError("Capital.com cash-flow timestamps are unavailable")
        start_utc = start.astimezone(UTC).replace(microsecond=0)
        end_utc = end.astimezone(UTC).replace(microsecond=0)
        if start_utc >= end_utc:
            return Decimal("0")

        with self._cash_flow_lock:
            now = datetime.now(UTC)
            query_start = start_utc
            if self._cash_flow_cursor is not None:
                query_start = max(start_utc, self._cash_flow_cursor - self._cash_flow_overlap)
            already_queried = (
                self._cash_flow_last_query_at is not None
                and now - self._cash_flow_last_query_at < self._cash_flow_throttle
                and self._cash_flow_cursor is not None
                and end_utc <= self._cash_flow_cursor
            )
            if not already_queried:
                cursor = query_start
                while cursor < end_utc:
                    window_end = min(cursor + timedelta(days=1), end_utc)
                    try:
                        rows = getter(cursor, window_end)
                    except Exception as exc:  # noqa: BLE001 - broker failure is explicit
                        raise BrokerError("Capital.com cash-flow history unavailable") from exc
                    if not isinstance(rows, Sequence):
                        raise BrokerError("Capital.com transaction list is unavailable")
                    for index, row in enumerate(rows):
                        self._remember_cash_flow(row, window_end, index)
                    cursor = window_end
                self._cash_flow_cursor = max(self._cash_flow_cursor or end_utc, end_utc)
                self._cash_flow_last_query_at = now

            return sum(
                (
                    amount
                    for timestamp, amount in self._cash_flow_records.values()
                    if start_utc <= timestamp <= end_utc
                ),
                start=Decimal("0"),
            )

    def _remember_cash_flow(self, row: object, window_end: datetime, index: int) -> None:
        if not isinstance(row, Mapping):
            raise BrokerError("Capital.com transaction row is unavailable")
        kind = str(row.get("transactionType", row.get("type", ""))).upper()
        if kind not in {"DEPOSIT", "WITHDRAWAL", "WITHDRAW"}:
            return
        raw = next(
            (row.get(name) for name in ("size", "amount", "cashAmount", "value") if name in row),
            None,
        )
        try:
            amount = Decimal(str(raw))
        except (InvalidOperation, TypeError, ValueError):
            raise BrokerError("Capital.com cash-flow amount is unavailable") from None
        if not amount.is_finite():
            raise BrokerError("Capital.com cash-flow amount is unavailable")
        raw_time = next(
            (
                row.get(name)
                for name in (
                    "dateUtc",
                    "dateUTC",
                    "transactionDate",
                    "timestamp",
                    "createdAt",
                )
                if row.get(name) is not None
            ),
            None,
        )
        if raw_time is None:
            timestamp = window_end
        else:
            try:
                timestamp = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
                if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                    raise ValueError
                timestamp = timestamp.astimezone(UTC).replace(microsecond=0)
            except (TypeError, ValueError):
                raise BrokerError("Capital.com cash-flow timestamp is unavailable") from None
        reference = str(row.get("reference") or row.get("transactionId") or "").strip()
        if not reference:
            reference = f"anonymous:{timestamp.isoformat()}:{kind}:{amount}:{index}"
        self._cash_flow_records[reference] = (
            timestamp,
            abs(amount) if kind == "DEPOSIT" else -abs(amount),
        )

    @property
    def place_order(self) -> Callable[[OrderRequest], OrderReceipt]:
        """Expose the inner broker's method; only the OrderManager may call it."""
        return self._broker.place_order

    def modify_position(
        self, deal_id: str, *, stop_level: Decimal, profit_level: Decimal | None = None
    ) -> str:
        return self._broker.modify_position(
            deal_id, stop_level=stop_level, profit_level=profit_level
        )

    def close_position(self, deal_id: str) -> str:
        return self._broker.close_position(deal_id)

    def close_partial(self, deal_id: str, size: Decimal) -> str:
        return self._broker.close_partial(deal_id, size)

    def cancel_working_order(self, deal_id: str) -> str:
        return self._broker.cancel_working_order(deal_id)
