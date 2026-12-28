"""Demo-only Capital.com broker adapter with fail-closed order handling."""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager, contextmanager
from dataclasses import replace
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Protocol

from trader.execution.brokers.base import (
    BatchOrderError,
    BrokerError,
    BrokerProtocolError,
    Direction,
    OrderReceipt,
    OrderRejected,
    OrderRequest,
    Position,
    TradingDisabledError,
)
from trader.integrations.capital_com.client import (
    CapitalComError,
    current_order_timing_context,
    order_timing_context,
)

_REFUSED_STATUS = frozenset({400, 403, 404, 422})
LOGGER = logging.getLogger(__name__)


def _bounded_retry_client_id(client_order_id: str) -> str:
    """Keep the broker retry id within the execution id limit."""
    suffix = "-retry1"
    if len(client_order_id) + len(suffix) <= 36:
        return f"{client_order_id}{suffix}"
    digest = hashlib.sha256(client_order_id.encode("utf-8")).hexdigest()[:8]
    prefix_length = 36 - len(suffix) - len(digest) - 1
    return f"{client_order_id[:prefix_length]}-{digest}{suffix}"


class _CapitalComClient(Protocol):
    @property
    def environment(self) -> str: ...

    def account_info(self) -> Mapping[str, object]: ...

    def market_details(self, epic: str) -> Mapping[str, object]: ...

    def get_positions(self) -> list[Mapping[str, object]]: ...

    def get_working_orders(self) -> list[Mapping[str, object]]: ...

    def get_activity(self, start: datetime, end: datetime) -> list[Mapping[str, object]]: ...

    def get_transactions(self, start: datetime, end: datetime) -> list[Mapping[str, object]]: ...

    def open_position(self, payload: Mapping[str, object]) -> Mapping[str, object]: ...

    def reduce_position(self, payload: Mapping[str, object]) -> Mapping[str, object]: ...

    def confirm_deal(self, deal_reference: str) -> Mapping[str, object]: ...

    def modify_position(
        self, deal_id: str, payload: Mapping[str, object]
    ) -> Mapping[str, object]: ...

    def close_position(self, deal_id: str) -> Mapping[str, object]: ...

    def cancel_working_order(self, deal_id: str) -> Mapping[str, object]: ...


def _decimal(value: object, field: str, *, optional: bool = False) -> Decimal | None:
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, str | int | float | Decimal):
        raise BrokerProtocolError(f"Capital.com response has invalid {field}")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise BrokerProtocolError(f"Capital.com response has invalid {field}") from None
    if not result.is_finite():
        raise BrokerProtocolError(f"Capital.com response has invalid {field}")
    return result


def _required_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BrokerProtocolError(f"Capital.com response is missing {field}")
    return value


def _object(value: object, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise BrokerProtocolError(f"Capital.com response has invalid {field}")
    return value


def _position(payload: Mapping[str, object]) -> Position:
    position = _object(payload.get("position"), "position")
    market = _object(payload.get("market"), "market")
    direction_text = _required_text(position.get("direction"), "position.direction")
    try:
        direction = Direction(direction_text)
    except ValueError:
        raise BrokerProtocolError("Capital.com response has invalid position.direction") from None
    size = _decimal(position.get("size"), "position.size")
    level = _decimal(position.get("level"), "position.level")
    assert size is not None and level is not None
    if size <= 0 or level <= 0:
        raise BrokerProtocolError("Capital.com response has non-positive position values")
    return Position(
        deal_id=_required_text(position.get("dealId"), "position.dealId"),
        epic=_required_text(market.get("epic"), "market.epic"),
        direction=direction,
        size=size,
        level=level,
        stop_level=_decimal(position.get("stopLevel"), "position.stopLevel", optional=True),
        profit_level=_decimal(position.get("profitLevel"), "position.profitLevel", optional=True),
    )


class CapitalComBroker:
    """Capital.com adapter that cannot send orders unless explicitly enabled.

    It is permanently restricted to the demo host. Order enabling is a separate
    explicit constructor choice; application wiring remains disabled until the
    owner authorizes the demo round trip. Callers must persist the client order
    id and intent before invoking this adapter (the durable order manager is T-026).
    """

    # The underlying httpx client is safe for concurrent requests.  This marker
    # lets the execution gate overlap independent read-only reconciliation calls
    # without changing the conservative behavior of other broker adapters.
    parallel_read_safe = True
    auto_recover_exact_unresolved = True

    def __init__(self, client: _CapitalComClient, *, enable_demo_orders: bool = False) -> None:
        if client.environment != "demo":
            raise TradingDisabledError("CapitalComBroker only supports the demo environment")
        self._client = client
        self._enable_demo_orders = enable_demo_orders
        self._write_lock = threading.Lock()
        self._used_order_ids: set[str] = set()
        self._batch_retry_guard: Callable[[], None] | None = None

    def set_batch_retry_guard(self, guard: Callable[[], None] | None) -> None:
        """Install the manager's control/lease check for a bounded retry."""

        self._batch_retry_guard = guard

    @contextmanager
    def timing_context(self, cycle_id: str, operation_class: str) -> Iterator[None]:
        """Carry the manager's parent cycle into Capital.com timing rows."""
        with order_timing_context(None, cycle_id=cycle_id, operation_class=operation_class):
            yield

    def _operation_context(self, operation_class: str) -> AbstractContextManager[object]:
        current = current_order_timing_context()
        cycle_id = current.cycle_id if current is not None else f"system:{operation_class}"
        return order_timing_context(None, cycle_id=cycle_id, operation_class=operation_class)

    def get_positions(self) -> Sequence[Position]:
        return tuple(_position(item) for item in self._client.get_positions())

    def get_open_orders(self) -> Sequence[Mapping[str, object]]:
        return tuple(self._client.get_working_orders())

    def get_working_orders(self) -> Sequence[Mapping[str, object]]:
        """Compatibility name for the Capital.com working-orders endpoint."""
        return self.get_open_orders()

    def get_account(self) -> Mapping[str, object]:
        return self._client.account_info()

    def get_market_details(self, epic: str) -> Mapping[str, object]:
        if not epic.strip():
            raise ValueError("epic must not be empty")
        return self._client.market_details(epic)

    def get_activity(self, start: datetime, end: datetime) -> Sequence[Mapping[str, object]]:
        return tuple(self._client.get_activity(start, end))

    def get_transactions(self, start: datetime, end: datetime) -> Sequence[Mapping[str, object]]:
        return tuple(self._client.get_transactions(start, end))

    def place_order(self, order: OrderRequest) -> OrderReceipt:
        with self._write_lock:
            return self._place_order(order, verify_position=True, reserve_order_id=False)

    def place_order_batch(self, order: OrderRequest) -> OrderReceipt:
        """Open one leg for a batch; the manager verifies all legs once afterward."""
        return self._place_order(order, verify_position=False)

    def place_orders_batch(
        self,
        orders: Sequence[OrderRequest],
        *,
        before_retry: Callable[[], None] | None = None,
    ) -> Sequence[OrderReceipt]:
        """Open a three-leg group concurrently after shared manager preflight.

        A definite 4xx refusal is retried once with a derived client id. Filled
        legs are never rolled back: they already carry their protective stop. A
        transport or confirmation ambiguity is returned as an ambiguous batch so
        the execution manager can pause and reconcile without retrying it.
        """
        if before_retry is None:
            before_retry = self._batch_retry_guard
        if len(orders) != 3:
            raise ValueError("Capital.com batch requires exactly three orders")
        prepare_session = getattr(self._client, "warm_session", None)
        session_prepare_started = time.perf_counter()
        if callable(prepare_session):
            prepare_session()
        session_prepare_ms = (time.perf_counter() - session_prepare_started) * 1000
        current = current_order_timing_context()
        cycle_id = current.cycle_id if current is not None else "system:entry_batch"
        operation_class = current.operation_class if current is not None else "entry"
        LOGGER.info(
            "capital batch session preparation cycle_id=%s client_order_id=null "
            "operation_class=%s ms=%.1f legs=%s",
            cycle_id,
            operation_class,
            session_prepare_ms,
            len(orders),
        )
        receipts: dict[str, OrderReceipt] = {}
        failures: list[tuple[OrderRequest, Exception]] = []
        pool_started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=3, thread_name_prefix="capital-order") as pool:
            futures = {
                order.client_order_id: pool.submit(self.place_order_batch, order)
                for order in orders
            }
            for order in orders:
                try:
                    receipts[order.client_order_id] = futures[order.client_order_id].result()
                except Exception as exc:  # noqa: BLE001 - classify below
                    failures.append((order, exc))
        pool_wall_ms = (time.perf_counter() - pool_started) * 1000
        LOGGER.info(
            "capital batch open_confirm pool timing cycle_id=%s client_order_id=null "
            "operation_class=%s legs=%s pool_wall_ms=%.1f accepted=%s failed=%s",
            cycle_id,
            operation_class,
            len(orders),
            pool_wall_ms,
            len(receipts),
            len(failures),
        )

        missing: list[tuple[OrderRequest, Exception]] = []
        ambiguous: list[tuple[OrderRequest, Exception]] = []
        for order, error in failures:
            if not isinstance(error, OrderRejected):
                ambiguous.append((order, error))
                continue
            retry_order = replace(
                order, client_order_id=_bounded_retry_client_id(order.client_order_id)
            )
            try:
                if before_retry is not None:
                    before_retry()
            except Exception as guard_error:  # noqa: BLE001 - guard is fail-closed
                # A control/lease guard runs before the retry request.  If it
                # blocks the retry, no second request was sent and the original
                # refusal remains a definite rejection.
                missing.append((order, guard_error))
                continue
            current = current_order_timing_context()
            retry_cycle_id = (
                current.cycle_id if current is not None else f"system:retry:{order.client_order_id}"
            )
            try:
                with order_timing_context(
                    retry_order.client_order_id,
                    cycle_id=retry_cycle_id,
                    operation_class="retry",
                ):
                    retry_receipt = self.place_order_batch(retry_order)
            except OrderRejected as retry_error:
                missing.append((order, retry_error))
            except Exception as retry_error:  # noqa: BLE001 - retry may be ambiguous
                # Any failure after the retry request may have reached the broker.
                ambiguous.append((order, retry_error))
            else:
                # Keep the logical leg id for the manager/journal while the broker
                # idempotency set retains the derived retry id used on the wire.
                receipts[order.client_order_id] = replace(
                    retry_receipt, client_order_id=order.client_order_id
                )

        if missing or ambiguous:
            ordered = tuple(
                receipts[order.client_order_id]
                for order in orders
                if order.client_order_id in receipts
            )
            failed = tuple(order for order, _error in (*missing, *ambiguous))
            rejected = tuple(order for order, _error in missing)
            uncertain = tuple(order for order, _error in ambiguous)
            raise BatchOrderError(
                "three-leg batch has refused and/or ambiguous leg(s) after one retry",
                receipts=ordered,
                failed_orders=failed,
                ambiguous=bool(uncertain),
                ambiguous_orders=uncertain,
                rejected_orders=rejected,
                rejected_errors=tuple(error for _order, error in missing),
                refusal_reason="; ".join(
                    str(error)
                    for failed_order, error in (*missing, *ambiguous)
                    if failed_order in failed
                )
                or "three-leg broker refusal",
            )
        return tuple(receipts[order.client_order_id] for order in orders)

    def _place_order(
        self,
        order: OrderRequest,
        *,
        verify_position: bool,
        reserve_order_id: bool = True,
    ) -> OrderReceipt:
        if not self._enable_demo_orders:
            raise TradingDisabledError("demo order placement is disabled")
        if order.size <= 0 or not order.size.is_finite():
            raise ValueError("order size must be finite and positive")
        if reserve_order_id:
            with self._write_lock:
                if order.client_order_id in self._used_order_ids:
                    raise BrokerError("client_order_id has already been submitted")
                # Reserve before the network call; ambiguous failures must not be retried
                # with the same in-process id. T-026 provides durable reservation.
                self._used_order_ids.add(order.client_order_id)
        elif order.client_order_id in self._used_order_ids:
            raise BrokerError("client_order_id has already been submitted")
        else:
            # The caller holds _write_lock for serialized single-order mutations.
            self._used_order_ids.add(order.client_order_id)
        broker_entered_ms = time.time() * 1000
        request_build_started = time.perf_counter()
        payload: dict[str, object] = {
            "epic": order.epic,
            "direction": order.direction.value,
            "size": float(order.size),
            "guaranteedStop": False,
            "stopLevel": float(order.stop_level),
        }
        if order.profit_level is not None:
            payload["profitLevel"] = float(order.profit_level)
        request_build_ms = (time.perf_counter() - request_build_started) * 1000
        request_started = time.perf_counter()
        open_request_started_ms = time.time() * 1000
        try:
            with order_timing_context(order.client_order_id):
                created = self._client.open_position(payload)
        except Exception as exc:
            # A 4xx on the order request itself means Capital.com did not accept it, so no
            # position exists. Anything else (timeout, 5xx) may have been accepted, so it
            # stays ambiguous.
            if getattr(exc, "status_code", None) in _REFUSED_STATUS:
                code = getattr(exc, "error_code", None)
                raise OrderRejected(code if isinstance(code, str) else None) from None
            raise
        open_response_received_ms = time.time() * 1000
        reference = _required_text(created.get("dealReference"), "dealReference")
        open_position_ms = (time.perf_counter() - request_started) * 1000
        confirm_started = time.perf_counter()
        confirm_request_started_ms = time.time() * 1000
        try:
            with order_timing_context(order.client_order_id):
                confirmation = self._client.confirm_deal(reference)
        except CapitalComError as exc:
            # Capital.com's demo confirmation endpoint can return 404 after the
            # position was accepted.  Never retry the mutation: prove acceptance
            # from the broker's current position snapshot when it uniquely matches
            # the submitted leg, otherwise keep the outcome ambiguous and fail closed.
            if exc.status_code != 404:
                raise
            recovered = self._recover_position_after_missing_confirmation(order)
            if recovered is not None:
                LOGGER.warning(
                    "Capital.com open confirmation returned 404; recovered accepted "
                    "position from broker snapshot deal_id=%s",
                    recovered.deal_id,
                )
                return OrderReceipt(order.client_order_id, reference, recovered.deal_id, recovered)
            raise BrokerProtocolError(
                "Capital.com open confirmation was not found and the position was not "
                "uniquely recoverable"
            ) from None
        confirm_response_received_ms = time.time() * 1000
        confirm_ms = (time.perf_counter() - confirm_started) * 1000
        current = current_order_timing_context()
        cycle_id = (
            current.cycle_id if current is not None else f"system:entry:{order.client_order_id}"
        )
        operation_class = current.operation_class if current is not None else "entry"
        LOGGER.info(
            "capital order leg span cycle_id=%s client_order_id=%s operation_class=%s "
            "thread=%s broker_entered_ms=%.1f open_request_started_ms=%.1f "
            "open_response_received_ms=%.1f confirm_request_started_ms=%.1f "
            "confirm_response_received_ms=%.1f",
            cycle_id,
            order.client_order_id,
            operation_class,
            threading.current_thread().name,
            broker_entered_ms,
            open_request_started_ms,
            open_response_received_ms,
            confirm_request_started_ms,
            confirm_response_received_ms,
        )
        LOGGER.info(
            "capital order leg timing cycle_id=%s client_order_id=%s operation_class=%s "
            "request_build_ms=%.1f open_http_ms=%.1f confirm_http_ms=%.1f "
            "leg_total_ms=%.1f open_position_ms=%.1f confirm_ms=%.1f total_ms=%.1f",
            cycle_id,
            order.client_order_id,
            operation_class,
            request_build_ms,
            open_position_ms,
            confirm_ms,
            (time.perf_counter() - request_started) * 1000,
            open_position_ms,
            confirm_ms,
            (time.perf_counter() - request_started) * 1000,
        )
        self._require_accepted(confirmation, "open")
        deals = confirmation.get("affectedDeals")
        if not isinstance(deals, list) or len(deals) != 1:
            raise BrokerProtocolError("Capital.com open confirmation is ambiguous")
        affected = _object(deals[0], "affectedDeals[0]")
        if affected.get("status") != "OPENED":
            raise BrokerProtocolError("Capital.com did not confirm the position opened")
        deal_id = _required_text(affected.get("dealId"), "affectedDeals[0].dealId")
        if not verify_position:
            opened = Position(
                deal_id=deal_id,
                epic=order.epic,
                direction=order.direction,
                size=order.size,
                level=order.reference_price,
                stop_level=order.stop_level,
                profit_level=order.profit_level,
            )
            return OrderReceipt(order.client_order_id, reference, deal_id, opened)
        positions = self._client.get_positions()
        matches: list[Position] = []
        for item in positions:
            position_data = item.get("position")
            if isinstance(position_data, Mapping) and position_data.get("dealId") == deal_id:
                matches.append(_position(item))
        if len(matches) != 1:
            raise BrokerProtocolError("Capital.com opened position was not uniquely confirmed")
        opened = matches[0]
        if (
            opened.epic != order.epic
            or opened.direction is not order.direction
            or opened.size != order.size
            or opened.stop_level != order.stop_level
        ):
            # The order was submitted with the stop in the same request. If the
            # broker's confirmed state differs, immediately request a close.
            try:
                close = self._client.close_position(deal_id)
                close_reference = _required_text(close.get("dealReference"), "close dealReference")
                self._require_accepted(
                    self._client.confirm_deal(close_reference), "protective close"
                )
            except Exception:
                raise BrokerProtocolError(
                    "Capital.com did not confirm the protective stop; close status is uncertain"
                ) from None
            raise BrokerProtocolError(
                "Capital.com did not retain the requested stop; a close was requested"
            )
        return OrderReceipt(order.client_order_id, reference, deal_id, opened)

    def _recover_position_after_missing_confirmation(self, order: OrderRequest) -> Position | None:
        """Return a uniquely matching open position after a confirmation 404."""
        try:
            positions = self._client.get_positions()
        except Exception:
            return None
        matches: list[Position] = []
        for item in positions:
            try:
                position = _position(item)
            except BrokerProtocolError:
                continue
            if (
                position.epic == order.epic
                and position.direction is order.direction
                and position.size == order.size
                and position.stop_level == order.stop_level
                and position.profit_level == order.profit_level
            ):
                matches.append(position)
        return matches[0] if len(matches) == 1 else None

    @staticmethod
    def _require_accepted(reply: Mapping[str, object], operation: str) -> None:
        status = reply.get("dealStatus")
        if status != "ACCEPTED":
            raise BrokerProtocolError(f"Capital.com did not confirm {operation}")

    def modify_position(
        self, deal_id: str, *, stop_level: Decimal, profit_level: Decimal | None = None
    ) -> str:
        if (
            not deal_id.strip()
            or not isinstance(stop_level, Decimal)
            or not stop_level.is_finite()
            or stop_level <= 0
        ):
            raise ValueError("deal_id and a positive finite Decimal stop_level are required")
        with self._write_lock:
            existing = next((p for p in self.get_positions() if p.deal_id == deal_id), None)
            if existing is None or existing.stop_level is None:
                raise BrokerError("position is not open with a confirmed protective stop")
            if existing.direction is Direction.BUY and stop_level < existing.stop_level:
                raise BrokerError("BUY stop modifications may not loosen the protective stop")
            if existing.direction is Direction.SELL and stop_level > existing.stop_level:
                raise BrokerError("SELL stop modifications may not loosen the protective stop")
            if existing.direction is Direction.BUY and stop_level >= existing.level:
                raise ValueError("BUY stop must remain below the position level")
            if existing.direction is Direction.SELL and stop_level <= existing.level:
                raise ValueError("SELL stop must remain above the position level")
            payload: dict[str, object] = {
                "guaranteedStop": False,
                "stopLevel": float(stop_level),
            }
            if profit_level is not None:
                if (
                    not isinstance(profit_level, Decimal)
                    or not profit_level.is_finite()
                    or profit_level <= 0
                ):
                    raise ValueError("profit_level must be finite and positive")
                payload["profitLevel"] = float(profit_level)
            with self._operation_context("protective_stop"):
                reply = self._client.modify_position(deal_id, payload)
                reference = _required_text(reply.get("dealReference"), "dealReference")
                self._require_accepted(
                    self._client.confirm_deal(reference), "position modification"
                )
            updated = next((p for p in self.get_positions() if p.deal_id == deal_id), None)
            if updated is None or updated.stop_level != stop_level:
                raise BrokerProtocolError("Capital.com did not confirm the modified stop")
            return reference

    def close_position(self, deal_id: str) -> str:
        if not deal_id.strip():
            raise ValueError("deal_id must not be empty")
        with self._write_lock:
            with self._operation_context("partial_exit"):
                reply = self._client.close_position(deal_id)
                reference = _required_text(reply.get("dealReference"), "dealReference")
                self._require_accepted(self._client.confirm_deal(reference), "position close")
            # A successful deal confirmation only acknowledges the close request.  The
            # broker can still leave the position open (or settle it asynchronously).  Do
            # not let the runtime report a false ``CLOSED`` state; the caller will retain
            # the managed position and retry reconciliation when this check fails.
            remaining = {position.deal_id for position in self.get_positions()}
            if deal_id in remaining:
                raise BrokerProtocolError(
                    "Capital.com confirmed the close request but the position is still open"
                )
            return reference

    def close_partial(self, deal_id: str, size: Decimal) -> str:
        """Reduce a position by ``size``.

        Capital.com has no partial-close call. With hedging off, an opposite-direction
        market order of that size nets against the open position. The result is verified
        from the broker's own position list; any other outcome is undone and raises.
        """
        if not deal_id.strip() or not isinstance(size, Decimal) or not size.is_finite():
            raise ValueError("deal_id and a finite Decimal size are required")
        if size <= 0:
            raise ValueError("partial close size must be positive")
        if not self._enable_demo_orders:
            raise TradingDisabledError("demo order placement is disabled")
        with self._write_lock:
            before = {p.deal_id: p for p in self.get_positions()}
            existing = before.get(deal_id)
            if existing is None:
                raise BrokerError("position is not open")
            if size >= existing.size:
                raise ValueError("partial close must be smaller than the open position")
            opposite = Direction.SELL if existing.direction is Direction.BUY else Direction.BUY
            with self._operation_context("partial_exit"):
                created = self._client.reduce_position(
                    {
                        "epic": existing.epic,
                        "direction": opposite.value,
                        "size": float(size),
                        "guaranteedStop": False,
                    }
                )
                reference = _required_text(created.get("dealReference"), "dealReference")
                self._require_accepted(self._client.confirm_deal(reference), "partial close")
            after = {p.deal_id: p for p in self.get_positions()}
            reduced = after.get(deal_id)
            stray = [
                p
                for key, p in after.items()
                if key not in before and p.epic == existing.epic and p.direction is opposite
            ]
            if (
                reduced is not None
                and not stray
                and reduced.size == existing.size - size
                and reduced.direction is existing.direction
                and reduced.stop_level == existing.stop_level
            ):
                return reference
            for extra in stray:
                try:
                    self._client.close_position(extra.deal_id)
                except Exception:
                    pass
            raise BrokerProtocolError(
                "Capital.com did not net the opposite order into the open position; "
                "stray opposite positions were closed"
            )

    def cancel_working_order(self, deal_id: str) -> str:
        if not deal_id.strip():
            raise ValueError("deal_id must not be empty")
        with self._write_lock:
            reply = self._client.cancel_working_order(deal_id)
            reference = _required_text(reply.get("dealReference"), "dealReference")
            self._require_accepted(
                self._client.confirm_deal(reference), "working-order cancellation"
            )
            return reference
