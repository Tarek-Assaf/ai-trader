from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.workers import MarketDataAnalystWorker, PerformanceAnalystWorker


class FakeGate:
    def __init__(self, result: Mapping[str, Any] | None = None) -> None:
        self.calls: list[tuple[str, str, Mapping[str, Any]]] = []
        self.result = result or {"bars": [{"close": 100.0}]}

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        self.calls.append((provider, operation, payload))
        return self.result


def envelope(
    *,
    sender: str = "chief",
    kind: str = "task",
    deadline: datetime | None = None,
    payload: Mapping[str, Any] | None = None,
) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m-market-1",
        task_id="task-market-1",
        **{"from": sender},
        to="market_data",
        priority="normal",
        kind=kind,
        created_at=now,
        deadline=deadline or now + timedelta(minutes=1),
        payload=payload
        or {"provider": "capital", "operation": "bars", "request": {"epic": "US100"}},
    )


@pytest.mark.asyncio
async def test_market_data_worker_uses_gate_and_returns_provenance():
    gate = FakeGate()
    worker = MarketDataAnalystWorker(gate)

    result = await worker.handle(envelope())

    assert result["msg_id"] == "m-market-1"
    assert result["task_id"] == "task-market-1"
    assert result["provider"] == "capital"
    assert result["operation"] == "bars"
    assert result["data"] == {"bars": [{"close": 100.0}]}
    assert gate.calls == [("capital", "bars", {"epic": "US100"})]


@pytest.mark.asyncio
async def test_market_data_worker_rejects_non_chief_or_non_task():
    worker = MarketDataAnalystWorker(FakeGate())

    with pytest.raises(PermissionError, match="come from chief"):
        await worker.handle(envelope(sender="research"))
    with pytest.raises(ValueError, match="task messages"):
        await worker.handle(envelope(kind="result"))


@pytest.mark.asyncio
async def test_market_data_worker_rejects_expired_or_malformed_requests():
    worker = MarketDataAnalystWorker(FakeGate())
    past = datetime.now(UTC) - timedelta(seconds=1)

    with pytest.raises(TimeoutError, match="deadline"):
        await worker.handle(envelope(deadline=past))
    with pytest.raises(ValueError, match="provider"):
        await worker.handle(envelope(payload={"operation": "bars", "request": {}}))
    with pytest.raises(ValueError, match="mapping"):
        await worker.handle(
            envelope(payload={"provider": "capital", "operation": "bars", "request": []})
        )


def performance_envelope(
    *,
    sender: str = "chief",
    kind: str = "task",
    payload: Mapping[str, Any] | None = None,
) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m-performance-1",
        task_id="task-performance-1",
        **{"from": sender},
        to="performance",
        priority="normal",
        kind=kind,
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload
        or {
            "trade_id": "deal-1",
            "journal": {
                "side": "buy",
                "entry_price": 100.0,
                "exit_price": 102.0,
                "close_reason": "take_profit",
            },
            "bars": [{"high": 103.0, "low": 99.0}],
        },
    )


@pytest.mark.asyncio
async def test_performance_worker_returns_deterministic_mfe_mae_and_is_idempotent():
    worker = PerformanceAnalystWorker(FakeGate())
    first = await worker.handle(performance_envelope())
    second = await worker.handle(performance_envelope())

    assert first == second
    assert first["outcome"] == "win"
    assert first["points"] == 2.0
    assert first["mfe_points"] == 3.0
    assert first["mae_points"] == -1.0
    assert first["close_reason"] == "take_profit"


@pytest.mark.asyncio
async def test_performance_worker_fetches_missing_redacted_inputs_through_gate():
    gate = FakeGate(
        {
            "side": "sell",
            "entry_price": 100.0,
            "exit_price": 98.0,
            "close_reason": "stop_loss",
        }
    )
    worker = PerformanceAnalystWorker(gate)
    result = await worker.handle(
        performance_envelope(payload={"trade_id": "deal-2"})
    )

    assert result["outcome"] == "win"
    assert gate.calls[:2] == [
        ("journal", "read_trade", {"trade_id": "deal-2"}),
        ("bars", "read_trade_window", {"trade_id": "deal-2"}),
    ]


@pytest.mark.asyncio
async def test_performance_worker_rejects_non_chief_or_malformed_journal():
    worker = PerformanceAnalystWorker(FakeGate())
    with pytest.raises(PermissionError, match="come from chief"):
        await worker.handle(performance_envelope(sender="research"))
    with pytest.raises(ValueError, match="trade_id"):
        await worker.handle(performance_envelope(payload={"trade_id": ""}))
