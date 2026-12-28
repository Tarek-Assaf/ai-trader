"""Offline contract tests for the Capital.com execution adapter."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from trader.execution.brokers.base import (
    BatchOrderError,
    BrokerError,
    BrokerProtocolError,
    Direction,
    OrderRejected,
    OrderRequest,
    TradingDisabledError,
)
from trader.execution.brokers.capital_com import CapitalComBroker
from trader.integrations.capital_com.client import CapitalComError


def position(
    *,
    deal_id: str = "deal-1",
    stop_level: float | None = 99.0,
    level: float = 101.0,
) -> dict[str, object]:
    return {
        "position": {
            "dealId": deal_id,
            "direction": "BUY",
            "size": 1.0,
            "level": level,
            "stopLevel": stop_level,
            "profitLevel": 110.0,
        },
        "market": {"epic": "US100"},
    }


def order() -> OrderRequest:
    return OrderRequest(
        client_order_id="local-001",
        epic="US100",
        direction=Direction.BUY,
        size=Decimal("1"),
        reference_price=Decimal("101"),
        stop_level=Decimal("99"),
        profit_level=Decimal("110"),
    )


class FakeCapitalClient:
    def __init__(self, *, environment: str = "demo") -> None:
        self.environment = environment
        self.calls: list[tuple[str, object]] = []
        self.position_rows: list[Mapping[str, object]] = [position()]
        self.confirm_reply: Mapping[str, object] = {
            "dealStatus": "ACCEPTED",
            "affectedDeals": [{"dealId": "deal-1", "status": "OPENED"}],
        }

    def account_info(self) -> Mapping[str, object]:
        self.calls.append(("account_info", None))
        return {"accounts": []}

    def market_details(self, epic: str) -> Mapping[str, object]:
        self.calls.append(("market_details", epic))
        return {"market": {"epic": epic}}

    def get_positions(self) -> list[Mapping[str, object]]:
        self.calls.append(("get_positions", None))
        return self.position_rows

    def get_working_orders(self) -> list[Mapping[str, object]]:
        self.calls.append(("get_working_orders", None))
        return [{"workingOrderData": {"dealId": "work-1"}}]

    def get_activity(self, start: datetime, end: datetime) -> list[Mapping[str, object]]:
        self.calls.append(("get_activity", (start, end)))
        return [{"dealId": "deal-1", "status": "ACCEPTED"}]

    def open_position(self, payload: Mapping[str, object]) -> Mapping[str, object]:
        self.calls.append(("open_position", payload))
        return {"dealReference": "open-ref"}

    def confirm_deal(self, deal_reference: str) -> Mapping[str, object]:
        self.calls.append(("confirm_deal", deal_reference))
        return self.confirm_reply

    def warm_session(self) -> None:
        self.calls.append(("warm_session", None))

    def modify_position(self, deal_id: str, payload: Mapping[str, object]) -> Mapping[str, object]:
        self.calls.append(("modify_position", (deal_id, payload)))
        row = position(stop_level=float(payload["stopLevel"]))
        self.position_rows = [row]
        return {"dealReference": "modify-ref"}

    def close_position(self, deal_id: str) -> Mapping[str, object]:
        self.calls.append(("close_position", deal_id))
        self.position_rows = [
            row for row in self.position_rows if row["position"]["dealId"] != deal_id
        ]
        return {"dealReference": "close-ref"}

    def cancel_working_order(self, deal_id: str) -> Mapping[str, object]:
        self.calls.append(("cancel_working_order", deal_id))
        return {"dealReference": "cancel-ref"}


def test_demo_orders_are_disabled_by_default_before_any_request() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client)

    with pytest.raises(TradingDisabledError, match="disabled"):
        broker.place_order(order())

    assert client.calls == []


def test_live_environment_is_rejected_even_if_order_flag_is_enabled() -> None:
    with pytest.raises(TradingDisabledError, match="demo environment"):
        CapitalComBroker(FakeCapitalClient(environment="live"), enable_demo_orders=True)


def test_order_attaches_stop_and_confirms_open_position() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)

    receipt = broker.place_order(order())

    assert receipt.client_order_id == "local-001"
    assert receipt.deal_reference == "open-ref"
    assert receipt.deal_id == "deal-1"
    assert receipt.position.stop_level == Decimal("99.0")
    sent = next(value for name, value in client.calls if name == "open_position")
    assert isinstance(sent, Mapping)
    assert sent["guaranteedStop"] is False
    assert sent["stopLevel"] == 99.0
    assert ("confirm_deal", "open-ref") in client.calls


def test_batch_order_logs_dispatch_and_request_spans_without_extra_reads(caplog) -> None:
    caplog.set_level("INFO", logger="trader.execution.brokers.capital_com")
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)

    receipt = broker.place_order_batch(order())

    assert receipt.deal_id == "deal-1"
    assert receipt.position.deal_id == "deal-1"
    assert receipt.position.stop_level == Decimal("99.0")
    assert not any(name == "get_positions" for name, _ in client.calls)
    messages = [record.getMessage() for record in caplog.records]
    span = next(message for message in messages if message.startswith("capital order leg span"))
    assert "open_request_started_ms=" in span
    assert "open_response_received_ms=" in span
    assert "confirm_request_started_ms=" in span
    assert "confirm_response_received_ms=" in span
    assert "cycle_id=system:entry:local-001" in span
    assert "client_order_id=local-001" in span
    assert "operation_class=entry" in span


def test_batch_orders_use_one_open_confirmation_per_leg_without_position_reads() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    orders = tuple(replace(order(), client_order_id=f"local-00{index}") for index in range(1, 4))

    receipts = broker.place_orders_batch(orders)

    assert len(receipts) == 3
    assert sum(name == "open_position" for name, _ in client.calls) == 3
    assert sum(name == "confirm_deal" for name, _ in client.calls) == 3
    assert not any(name == "get_positions" for name, _ in client.calls)


def test_batch_prepares_shared_session_before_open_requests() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    orders = tuple(replace(order(), client_order_id=f"local-00{index}") for index in range(1, 4))

    broker.place_orders_batch(orders)

    names = [name for name, _ in client.calls]
    assert names.count("warm_session") == 1
    assert names.index("warm_session") < names.index("open_position")


def test_batch_definite_leg_refusal_retries_once_and_keeps_filled_legs() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    orders = tuple(replace(order(), client_order_id=f"local-00{index}") for index in range(1, 4))
    original = broker.place_order_batch
    calls: list[str] = []

    def refuse_second_leg(candidate: OrderRequest):
        calls.append(candidate.client_order_id)
        if candidate.client_order_id in {"local-002", "local-002-retry1"}:
            raise OrderRejected("invalid stop")
        return original(candidate)

    broker.place_order_batch = refuse_second_leg  # type: ignore[method-assign]

    with pytest.raises(BatchOrderError) as raised:
        broker.place_orders_batch(orders)

    error = raised.value
    assert error.ambiguous is False
    assert [receipt.client_order_id for receipt in error.receipts] == ["local-001", "local-003"]
    assert [candidate.client_order_id for candidate in error.failed_orders] == ["local-002"]
    assert calls.count("local-002") == 1
    assert calls.count("local-002-retry1") == 1
    assert not any(name == "close_position" for name, _ in client.calls)


def test_batch_retry_guard_runs_before_a_refused_leg_is_retried() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    orders = tuple(replace(order(), client_order_id=f"local-00{index}") for index in range(1, 4))
    original = broker.place_order_batch
    checks = 0

    def refuse_second_leg(candidate: OrderRequest):
        if candidate.client_order_id in {"local-002", "local-002-retry1"}:
            raise OrderRejected("rate limited")
        return original(candidate)

    def stop_retry() -> None:
        nonlocal checks
        checks += 1
        raise RuntimeError("execution was paused")

    broker.place_order_batch = refuse_second_leg  # type: ignore[method-assign]
    with pytest.raises(BatchOrderError) as raised:
        broker.place_orders_batch(orders, before_retry=stop_retry)

    assert checks == 1
    assert raised.value.ambiguous is False
    assert [candidate.client_order_id for candidate in raised.value.failed_orders] == ["local-002"]
    assert [candidate.client_order_id for candidate in raised.value.rejected_orders] == [
        "local-002"
    ]


def test_batch_classifies_mixed_ambiguous_and_refused_legs() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    orders = tuple(replace(order(), client_order_id=f"local-00{index}") for index in range(1, 4))
    original = broker.place_order_batch

    def mixed(candidate: OrderRequest):
        if candidate.client_order_id in {"local-002", "local-002-retry1"}:
            raise OrderRejected("invalid stop")
        if candidate.client_order_id == "local-003":
            raise TimeoutError("reply lost")
        return original(candidate)

    broker.place_order_batch = mixed  # type: ignore[method-assign]
    with pytest.raises(BatchOrderError) as raised:
        broker.place_orders_batch(orders)

    error = raised.value
    assert error.ambiguous is True
    assert [candidate.client_order_id for candidate in error.rejected_orders] == ["local-002"]
    assert [candidate.client_order_id for candidate in error.ambiguous_orders] == ["local-003"]
    assert {candidate.client_order_id for candidate in error.failed_orders} == {
        "local-002",
        "local-003",
    }


def test_batch_retry_client_ids_stay_bounded_for_long_retry_cycle() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client, enable_demo_orders=True)
    cycle_id = "tai-tv-20261216T011805-US100-retry"
    orders = tuple(
        replace(
            order(),
            client_order_id=f"{cycle_id[:23]}-{index:08d}-tp{index}",
        )
        for index in range(1, 4)
    )
    calls: list[str] = []

    def refuse(candidate: OrderRequest):
        calls.append(candidate.client_order_id)
        raise OrderRejected("error.invalid.stoploss.maxvalue: 87.6")

    broker.place_order_batch = refuse  # type: ignore[method-assign]

    with pytest.raises(BatchOrderError):
        broker.place_orders_batch(orders)

    assert calls
    assert all(len(client_id) <= 36 for client_id in calls)


def test_rejected_confirmation_never_claims_open_success() -> None:
    client = FakeCapitalClient()
    client.confirm_reply = {"dealStatus": "REJECTED", "affectedDeals": []}
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(BrokerProtocolError, match="did not confirm open"):
        broker.place_order(order())

    assert not any(name == "get_positions" for name, _ in client.calls)


def test_missing_confirmation_recovers_unique_broker_position_without_retry() -> None:
    client = FakeCapitalClient()
    client.confirm_reply = {"dealStatus": "ACCEPTED", "affectedDeals": []}

    def missing(_reference: str) -> Mapping[str, object]:
        raise CapitalComError(404, "confirms")

    client.confirm_deal = missing
    broker = CapitalComBroker(client, enable_demo_orders=True)

    receipt = broker.place_order(order())

    assert receipt.deal_id == "deal-1"
    assert sum(name == "open_position" for name, _ in client.calls) == 1
    assert sum(name == "get_positions" for name, _ in client.calls) == 1


def test_missing_confirmation_without_unique_position_stays_ambiguous() -> None:
    client = FakeCapitalClient()

    def missing(_reference: str) -> Mapping[str, object]:
        raise CapitalComError(404, "confirms")

    client.confirm_deal = missing
    client.position_rows = []
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(BrokerProtocolError, match="not uniquely recoverable"):
        broker.place_order(order())


def test_missing_confirmed_stop_requests_close_and_never_returns_receipt() -> None:
    client = FakeCapitalClient()
    client.position_rows = [position(stop_level=None)]
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(BrokerProtocolError, match="close was requested"):
        broker.place_order(order())

    assert any(name == "close_position" for name, _ in client.calls)


def test_ambiguous_open_cannot_be_retried_with_same_client_order_id() -> None:
    client = FakeCapitalClient()
    client.confirm_reply = {
        "dealStatus": "ACCEPTED",
        "affectedDeals": [
            {"dealId": "deal-1", "status": "OPENED"},
            {"dealId": "deal-2", "status": "OPENED"},
        ],
    }
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(BrokerProtocolError, match="ambiguous"):
        broker.place_order(order())
    request_count = sum(name == "open_position" for name, _ in client.calls)

    with pytest.raises(BrokerError, match="already been submitted"):
        broker.place_order(order())
    assert sum(name == "open_position" for name, _ in client.calls) == request_count == 1


def test_buy_stop_cannot_be_loosened() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client)

    with pytest.raises(BrokerError, match="may not loosen"):
        broker.modify_position("deal-1", stop_level=Decimal("98"))


def test_modify_close_cancel_and_polling_use_confirmed_references() -> None:
    client = FakeCapitalClient()
    broker = CapitalComBroker(client)
    now = datetime(2026, 1, 1, tzinfo=UTC)

    assert broker.modify_position("deal-1", stop_level=Decimal("100")) == "modify-ref"
    assert broker.close_position("deal-1") == "close-ref"
    assert broker.cancel_working_order("work-1") == "cancel-ref"
    assert broker.get_account()["accounts"] == []
    assert broker.get_market_details("US100")["market"]["epic"] == "US100"
    assert broker.get_positions() == ()
    assert broker.get_open_orders()[0]["workingOrderData"]["dealId"] == "work-1"
    assert broker.get_activity(now, now + timedelta(hours=1))[0]["status"] == "ACCEPTED"


def test_close_requires_a_post_confirmation_flat_position() -> None:
    client = FakeCapitalClient()

    def leave_open(deal_id: str) -> Mapping[str, object]:
        client.calls.append(("close_position", deal_id))
        return {"dealReference": "close-ref"}

    client.close_position = leave_open
    broker = CapitalComBroker(client)

    with pytest.raises(BrokerProtocolError, match="position is still open"):
        broker.close_position("deal-1")


class _HttpError(RuntimeError):
    def __init__(self, status_code, error_code=None):
        self.status_code, self.error_code = status_code, error_code
        super().__init__(f"HTTP {status_code}")


def test_a_refused_order_request_is_a_rejection_not_an_ambiguous_outcome() -> None:
    from trader.execution.brokers.base import OrderRejected

    client = FakeCapitalClient()

    def refuse(_payload):
        raise _HttpError(400, "error.invalid.stoploss.minvalue")

    client.open_position = refuse
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(OrderRejected, match="error.invalid.stoploss.minvalue"):
        broker.place_order(order())


def test_a_server_error_on_the_order_request_stays_ambiguous() -> None:
    from trader.execution.brokers.base import OrderRejected

    client = FakeCapitalClient()

    def fail(_payload):
        raise _HttpError(503)

    client.open_position = fail
    broker = CapitalComBroker(client, enable_demo_orders=True)

    with pytest.raises(_HttpError):
        broker.place_order(order())
    try:
        broker.place_order(order())
    except OrderRejected:
        raise AssertionError("a 5xx must not be treated as a clean rejection") from None
    except Exception:
        pass
