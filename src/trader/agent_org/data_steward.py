"""Read-only data quality checks for the shadow agent organization."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, MessageEnvelope, ToolAllowList


class DataStewardWorker(AgentBase):
    """Check bar-lake quality without mutating data or trading controls."""

    name = "data_steward"
    tools = ToolAllowList(read=("bar_lake.read", "data_quality.read"))

    def __init__(self, gate: GateClient) -> None:
        self._gate = gate
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("data-steward tasks must come from chief")
        if message.kind != "task":
            raise ValueError("data-steward accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("data-steward task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        payload = message.payload
        bars = payload.get("bars")
        if bars is None:
            fetched = await self._gate.request(
                "bar_lake", "read_window", payload.get("request", {})
            )
            bars = fetched.get("bars", ()) if isinstance(fetched, Mapping) else fetched
        if not isinstance(bars, Sequence) or isinstance(bars, str | bytes):
            raise ValueError("data-steward bars must be a sequence")
        report = self.inspect(
            tuple(item for item in bars if isinstance(item, Mapping)),
            expected_interval_seconds=float(payload.get("expected_interval_seconds", 60)),
            reference_time=payload.get("reference_time"),
            stale_after_seconds=float(payload.get("stale_after_seconds", 180)),
            outlier_pct=float(payload.get("outlier_pct", 0.10)),
            provider_snapshots=payload.get("provider_snapshots", {}),
        )
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            **report,
            "evidence_ids": tuple(message.evidence_ids),
            "write_access": False,
        }
        self._results[message.msg_id] = result
        return result

    @staticmethod
    def inspect(
        bars: Sequence[Mapping[str, Any]],
        *,
        expected_interval_seconds: float = 60,
        reference_time: datetime | str | None = None,
        stale_after_seconds: float = 180,
        outlier_pct: float = 0.10,
        provider_snapshots: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        timestamps: list[datetime] = []
        closes: list[float] = []
        for bar in bars:
            timestamp = bar.get("timestamp", bar.get("time", bar.get("ts")))
            parsed = DataStewardWorker._parse_time(timestamp)
            if parsed is not None:
                timestamps.append(parsed)
            close = bar.get("close")
            if isinstance(close, int | float) and close == close:
                closes.append(float(close))
        timestamps.sort()
        duplicate_count = len(timestamps) - len({item.isoformat() for item in timestamps})
        gap_count = sum(
            1
            for left, right in zip(timestamps, timestamps[1:], strict=False)
            if (right - left).total_seconds() > expected_interval_seconds * 1.5
        )
        outlier_count = sum(
            1
            for left, right in zip(closes, closes[1:], strict=False)
            if left and abs(right / left - 1.0) > outlier_pct
        )
        now = DataStewardWorker._parse_time(reference_time) or datetime.now(UTC)
        latest = max(timestamps, default=None)
        stale = latest is None or (now - latest).total_seconds() > stale_after_seconds
        future_clock = latest is not None and (latest - now).total_seconds() > 60
        disagreement = DataStewardWorker._provider_disagreement(provider_snapshots or {})
        issues: list[str] = []
        if gap_count:
            issues.append("gaps")
        if duplicate_count:
            issues.append("duplicates")
        if outlier_count:
            issues.append("outliers")
        if stale:
            issues.append("stale")
        if future_clock:
            issues.append("clock_drift")
        if disagreement:
            issues.append("provider_disagreement")
        return {
            "bars_seen": len(bars),
            "latest_at": latest.isoformat() if latest else None,
            "gap_count": gap_count,
            "duplicate_count": duplicate_count,
            "outlier_count": outlier_count,
            "stale": stale,
            "clock_drift": future_clock,
            "provider_disagreement": disagreement,
            "issues": tuple(issues),
            "quarantine": bool(issues),
        }

    @staticmethod
    def _parse_time(value: datetime | str | None) -> datetime | None:
        if isinstance(value, datetime):
            return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
            return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
        return None

    @staticmethod
    def _provider_disagreement(snapshots: Mapping[str, Any]) -> bool:
        values: list[float] = []
        for value in snapshots.values():
            if isinstance(value, Mapping):
                value = value.get("close", value.get("price"))
            if isinstance(value, int | float) and value == value:
                values.append(float(value))
        if not values:
            return False
        return max(values) - min(values) > max(abs(values[0]) * 0.001, 0.000001)


DataSteward = DataStewardWorker
