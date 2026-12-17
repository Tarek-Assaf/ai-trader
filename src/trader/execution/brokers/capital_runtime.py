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

_HISTORY_WINDOW = timedelta(days=1)
_HISTORY_REFRESH = timedelta(seconds=30)
_HISTORY_END_MARGIN = timedelta(seconds=15)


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
        concurrent_leg_submission: bool = False,
    ) -> None:
        fields.require_verified()
        self._client = client
        self._fields = fields
        self._contract_size = contract_size
        self._broker = CapitalComBroker(client, enable_demo_orders=True)
        self._batch_submission_enabled = concurrent_leg_submission
        self._batch_retry_guard: Callable[[], None] | None = None
        self._cash_flow_lock = RLock()
        self._cash_flow_records: dict[str, tuple[datetime, Decimal]] = {}
        self._cash_flow_from: datetime | None = None
        self._cash_flow_to: datetime | None = None
        self._cash_flow_last_cash: Decimal | None = None
        self._cash_flow_cash_changed = False
        self._clock: Callable[[], datetime] = lambda: datetime.now(UTC)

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
        with self._cash_flow_lock:
            # A moved cash balance may be a deposit or withdrawal: re-read history sooner.
            if self._cash_flow_last_cash not in (None, snapshot.cash):
                self._cash_flow_cash_changed = True
            self._cash_flow_last_cash = snapshot.cash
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
        """Return deposits minus withdrawals dated after ``start`` and up to ``end``.

        Trade transactions are excluded.  Capital.com accepts at most one day per
        request, so longer gaps are read in one-day windows, and progress is kept
        if a later window fails.  The history is re-read when it is 30 seconds old
        or the cash balance moved; each re-read covers the last day, so a late
        posting is picked up, and rows are keyed by reference so none counts twice.
        """
        getter = getattr(self._client, "get_transactions", None)
        if not callable(getter):
            return Decimal("0")
        if start.tzinfo is None or end.tzinfo is None:
            raise BrokerError("Capital.com cash-flow timestamps are unavailable")
        start_utc = start.astimezone(UTC).replace(microsecond=0)
        end_utc = end.astimezone(UTC).replace(microsecond=0)

        with self._cash_flow_lock:
            # Capital.com rejects a window ending even slightly after its own clock.
            limit = min(end_utc, self._clock().replace(microsecond=0) - _HISTORY_END_MARGIN)
            cursor: datetime | None = None
            covered_from, covered_to = self._cash_flow_from, self._cash_flow_to
            if start_utc < limit:
                if (
                    covered_from is None
                    or covered_to is None
                    or not covered_from <= start_utc <= covered_to
                ):
                    cursor = start_utc
                    self._cash_flow_from = self._cash_flow_to = start_utc
                elif limit - covered_to >= _HISTORY_REFRESH or self._cash_flow_cash_changed:
                    cursor = max(covered_from, min(covered_to, limit - _HISTORY_WINDOW))
            if cursor is not None:
                while cursor < limit:
                    window_end = min(cursor + _HISTORY_WINDOW, limit)
                    try:
                        rows = getter(cursor, window_end)
                    except Exception as exc:  # noqa: BLE001 - broker failure is explicit
                        raise BrokerError("Capital.com cash-flow history unavailable") from exc
                    if not isinstance(rows, Sequence):
                        raise BrokerError("Capital.com transaction list is unavailable")
                    for row in rows:
                        self._remember_cash_flow(row)
                    cursor = window_end
                    self._cash_flow_to = max(self._cash_flow_to or window_end, window_end)
                self._cash_flow_cash_changed = False

            return sum(
                (
                    amount
                    for timestamp, amount in self._cash_flow_records.values()
                    if start_utc < timestamp <= end_utc
                ),
                start=Decimal("0"),
            )

    def _remember_cash_flow(self, row: object) -> None:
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
        raw_time = row.get("dateUtc", row.get("dateUTC"))
        try:
            timestamp = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
        except ValueError:
            raise BrokerError("Capital.com cash-flow timestamp is unavailable") from None
        # ``dateUtc`` carries no offset (see the closed-trade ledger); it is UTC.
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        timestamp = timestamp.astimezone(UTC).replace(microsecond=0)
        reference = str(row.get("reference") or row.get("transactionId") or "").strip()
        if not reference:
            reference = f"anonymous:{timestamp.isoformat()}:{kind}:{amount}"
        self._cash_flow_records[reference] = (
            timestamp,
            abs(amount) if kind == "DEPOSIT" else -abs(amount),
        )

    @property
    def place_order(self) -> Callable[[OrderRequest], OrderReceipt]:
        """Expose the inner broker's method; only the OrderManager may call it."""
        return self._broker.place_order

    @property
    def batch_submission_enabled(self) -> bool:
        """Whether the runtime may opt into concurrent three-leg submission.

        The method is always exposed for an explicit paper/demo experiment, but
        the manager must keep using its established sequential path by default.
        """

        return self._batch_submission_enabled

    def set_batch_retry_guard(self, guard: Callable[[], None] | None) -> None:
        """Install the manager's control check for a bounded broker retry."""

        self._batch_retry_guard = guard

    def place_orders_batch(self, orders: Sequence[OrderRequest]) -> Sequence[OrderReceipt]:
        """Delegate the opt-in concurrent batch to Capital.com."""
        if not self._batch_submission_enabled:
            raise BrokerError("concurrent batch submission is disabled")
        return self._broker.place_orders_batch(
            orders,
            before_retry=self._batch_retry_guard,
        )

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
