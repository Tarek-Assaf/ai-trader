"""Read-only Ops worker for the shadow agent organization.

Ops observes health and delivery signals and raises structured alerts. It cannot
restart, deploy, change configuration, or access broker credentials.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, MessageEnvelope, ToolAllowList


class OpsWorker(AgentBase):
    """Evaluate bounded health snapshots through read-only data paths."""

    name = "ops"
    tools = ToolAllowList(
        read=("health.read", "metrics.read", "backup.read", "delivery.read"),
    )

    def __init__(self, gate: GateClient) -> None:
        self._gate = gate
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("ops tasks must come from chief")
        if message.kind != "task":
            raise ValueError("ops accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("ops task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        snapshot = message.payload.get("health")
        if snapshot is None:
            snapshot = await self._gate.request("health", "read_snapshot", {})
        if not isinstance(snapshot, Mapping):
            raise ValueError("ops health snapshot must be a mapping")
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            **self.evaluate(snapshot),
            "evidence_ids": tuple(message.evidence_ids),
            "write_access": False,
            "restart_allowed": False,
        }
        self._results[message.msg_id] = result
        return result

    @staticmethod
    def evaluate(
        snapshot: Mapping[str, Any],
        *,
        cpu_limit_pct: float = 80.0,
        memory_limit_pct: float = 85.0,
        disk_limit_pct: float = 85.0,
        backlog_limit: int = 100,
        latency_p95_limit_ms: float = 2500.0,
        backup_max_age_seconds: float = 86400.0,
        clock_drift_limit_ms: float = 50.0,
    ) -> Mapping[str, Any]:
        alerts: list[str] = []
        containers = snapshot.get("containers", ())
        if isinstance(containers, Sequence) and not isinstance(containers, str | bytes):
            for container in containers:
                if not isinstance(container, Mapping):
                    continue
                name = str(container.get("name", "unknown"))
                if str(container.get("status", "running")) != "running":
                    alerts.append(f"container_not_running:{name}")
                restarts = container.get("restart_count", 0)
                if isinstance(restarts, int | float) and restarts > 0:
                    alerts.append(f"container_restarted:{name}")

        OpsWorker._threshold(alerts, snapshot.get("cpu_pct"), cpu_limit_pct, "cpu_high")
        OpsWorker._threshold(alerts, snapshot.get("memory_pct"), memory_limit_pct, "memory_high")
        OpsWorker._threshold(alerts, snapshot.get("disk_pct"), disk_limit_pct, "disk_high")
        OpsWorker._threshold(alerts, snapshot.get("backlog_depth"), backlog_limit, "backlog_high")
        OpsWorker._threshold(
            alerts, snapshot.get("latency_p95_ms"), latency_p95_limit_ms, "latency_p95_high"
        )
        OpsWorker._threshold(
            alerts,
            snapshot.get("backup_age_seconds"),
            backup_max_age_seconds,
            "backup_stale",
        )
        OpsWorker._threshold(
            alerts,
            abs(snapshot.get("clock_drift_ms", 0.0) or 0.0),
            clock_drift_limit_ms,
            "clock_drift",
        )
        if snapshot.get("telegram_ok") is False:
            alerts.append("telegram_delivery_failed")
        if snapshot.get("tunnel_ok") is False:
            alerts.append("tunnel_unhealthy")
        return {
            "healthy": not alerts,
            "alerts": tuple(alerts),
            "checked_fields": (
                "containers",
                "cpu_pct",
                "memory_pct",
                "disk_pct",
                "backlog_depth",
                "latency_p95_ms",
                "backup_age_seconds",
                "telegram_ok",
                "tunnel_ok",
                "clock_drift_ms",
            ),
        }

    @staticmethod
    def _threshold(alerts: list[str], value: Any, limit: float, label: str) -> None:
        if isinstance(value, int | float) and value > limit:
            alerts.append(label)
