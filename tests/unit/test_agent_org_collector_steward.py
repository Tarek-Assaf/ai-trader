from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from trader.agent_org.collector import CollectorWorker
from trader.agent_org.data_steward import DataStewardWorker
from trader.agent_org.interfaces import MessageEnvelope


class FakeGate:
    def __init__(self, result: Mapping[str, Any]) -> None:
        self.result = result
        self.calls: list[tuple[str, str, Mapping[str, Any]]] = []

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        self.calls.append((provider, operation, payload))
        return self.result


def message(to: str, payload: Mapping[str, Any]) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id=f"m-{to}",
        task_id="task-t418",
        **{"from": "chief"},
        to=to,
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload,
    )


@pytest.mark.asyncio
async def test_collector_fans_out_read_only_requests_and_is_idempotent():
    gate = FakeGate(
        {
            "status": "ok",
            "bars": [{"close": 100.0}],
            "latest_at": "2027-01-01T10:00:00Z",
        }
    )
    worker = CollectorWorker(gate)
    payload = {
        "requests": [
            {"provider": "capital", "operation": "bars", "request": {"epic": "US100"}},
            {"provider": "histdata", "operation": "bars", "request": {"symbol": "NAS100"}},
        ]
    }

    first = await worker.handle(message("collector", payload))
    second = await worker.handle(message("collector", payload))

    assert first == second
    assert len(gate.calls) == 2
    assert [item["record_count"] for item in first["observations"]] == [1, 1]
    assert first["write_access"] is False


@pytest.mark.asyncio
async def test_collector_rejects_non_chief_and_malformed_request():
    worker = CollectorWorker(FakeGate({}))
    with pytest.raises(PermissionError, match="come from chief"):
        bad = message("collector", {"provider": "capital", "operation": "bars"})
        object.__setattr__(bad, "from_agent", "research")
        await worker.handle(bad)
    with pytest.raises(ValueError, match="provider"):
        await worker.handle(message("collector", {"operation": "bars", "request": {}}))


def test_data_steward_reports_quality_issues_without_mutation():
    reference = datetime(2027, 1, 1, 10, 5, tzinfo=UTC)
    bars = [
        {"timestamp": "2027-01-01T10:00:00Z", "close": 100.0},
        {"timestamp": "2027-01-01T10:00:00Z", "close": 100.0},
        {"timestamp": "2027-01-01T10:03:00Z", "close": 120.0},
    ]
    report = DataStewardWorker.inspect(
        bars,
        reference_time=reference,
        expected_interval_seconds=60,
        provider_snapshots={"capital": 100.0, "histdata": 101.0},
    )

    assert report["duplicate_count"] == 1
    assert report["gap_count"] == 1
    assert report["outlier_count"] == 1
    assert report["stale"] is False
    assert report["provider_disagreement"] is True
    assert report["quarantine"] is True


@pytest.mark.asyncio
async def test_data_steward_reads_bars_through_gate_and_is_idempotent():
    gate = FakeGate(
        {
            "bars": [
                {"timestamp": "2027-01-01T10:00:00Z", "close": 100.0},
                {"timestamp": "2027-01-01T10:01:00Z", "close": 100.1},
            ]
        }
    )
    worker = DataStewardWorker(gate)
    payload = {"request": {"epic": "US100"}, "reference_time": "2027-01-01T10:01:00Z"}
    first = await worker.handle(message("data_steward", payload))
    second = await worker.handle(message("data_steward", payload))

    assert first == second
    assert gate.calls == [("bar_lake", "read_window", {"epic": "US100"})]
    assert first["issues"] == ()
    assert first["write_access"] is False
