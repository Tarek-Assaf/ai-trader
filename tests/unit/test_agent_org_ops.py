from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.ops import OpsWorker


class FakeGate:
    def __init__(self, result: Mapping[str, Any]) -> None:
        self.result = result
        self.calls: list[tuple[str, str, Mapping[str, Any]]] = []

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        self.calls.append((provider, operation, payload))
        return self.result


def message(payload: Mapping[str, Any]) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m-ops",
        task_id="task-t418-ops",
        **{"from": "chief"},
        to="ops",
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload,
    )


def test_ops_evaluate_reports_thresholds_without_restart():
    report = OpsWorker.evaluate(
        {
            "containers": [
                {"name": "core", "status": "running", "restart_count": 1},
                {"name": "worker", "status": "stopped", "restart_count": 0},
            ],
            "cpu_pct": 81,
            "memory_pct": 10,
            "disk_pct": 10,
            "backlog_depth": 0,
            "latency_p95_ms": 3000,
            "backup_age_seconds": 10,
            "telegram_ok": True,
            "tunnel_ok": False,
            "clock_drift_ms": 60,
        }
    )

    assert report["healthy"] is False
    assert "container_restarted:core" in report["alerts"]
    assert "container_not_running:worker" in report["alerts"]
    assert "cpu_high" in report["alerts"]
    assert "latency_p95_high" in report["alerts"]
    assert "tunnel_unhealthy" in report["alerts"]


@pytest.mark.asyncio
async def test_ops_reads_snapshot_through_gate_and_is_idempotent():
    gate = FakeGate(
        {
            "containers": [{"name": "core", "status": "running", "restart_count": 0}],
            "cpu_pct": 20,
            "memory_pct": 20,
            "disk_pct": 20,
            "backlog_depth": 0,
            "latency_p95_ms": 100,
            "backup_age_seconds": 10,
            "telegram_ok": True,
            "tunnel_ok": True,
            "clock_drift_ms": 1,
        }
    )
    worker = OpsWorker(gate)
    first = await worker.handle(message({}))
    second = await worker.handle(message({}))

    assert first == second
    assert gate.calls == [("health", "read_snapshot", {})]
    assert first["healthy"] is True
    assert first["write_access"] is False
    assert first["restart_allowed"] is False


@pytest.mark.asyncio
async def test_ops_rejects_wrong_sender_and_expired_task():
    worker = OpsWorker(FakeGate({}))
    with pytest.raises(PermissionError, match="come from chief"):
        bad = message({})
        object.__setattr__(bad, "from_agent", "research")
        await worker.handle(bad)
    past = datetime.now(UTC) - timedelta(seconds=1)
    expired = MessageEnvelope(
        msg_id="m-expired",
        task_id="task-expired",
        **{"from": "chief"},
        to="ops",
        priority="normal",
        kind="task",
        created_at=past,
        deadline=past,
        payload={"health": {}},
    )
    with pytest.raises(TimeoutError, match="deadline"):
        await worker.handle(expired)
