"""Shadow-only collector contracts for the agent organization.

The collector asks an injected API Gate for provider data and returns
provenance/health metadata. It never writes a lake, broker, risk setting, or
gate; credentials remain inside the gate.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, MessageEnvelope, ToolAllowList


class CollectorWorker(AgentBase):
    """Collect allow-listed source snapshots through the read-only API Gate."""

    name = "collector"
    tools = ToolAllowList(
        read=("collector.read", "bar_lake.read", "news.read", "calendar.read"),
        network=("api_gate.read",),
    )

    def __init__(self, gate: GateClient) -> None:
        self._gate = gate
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("collector tasks must come from chief")
        if message.kind != "task":
            raise ValueError("collector accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("collector task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        requests = message.payload.get("requests")
        if requests is None:
            requests = (message.payload,)
        if not isinstance(requests, Sequence) or isinstance(requests, str | bytes):
            raise ValueError("collector requests must be a sequence")
        normalized = tuple(self._validate_request(item) for item in requests)
        observations = await asyncio.gather(
            *(
                self._collect(provider, operation, request)
                for provider, operation, request in normalized
            )
        )
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "observations": tuple(observations),
            "evidence_ids": tuple(message.evidence_ids),
            "write_access": False,
        }
        self._results[message.msg_id] = result
        return result

    @staticmethod
    def _validate_request(item: Any) -> tuple[str, str, Mapping[str, Any]]:
        if not isinstance(item, Mapping):
            raise ValueError("collector request must be a mapping")
        provider = item.get("provider")
        operation = item.get("operation")
        request = item.get("request", {})
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("collector provider is required")
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("collector operation is required")
        if not isinstance(request, Mapping):
            raise ValueError("collector request payload must be a mapping")
        return provider.strip(), operation.strip(), request

    async def _collect(
        self, provider: str, operation: str, request: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        response = await self._gate.request(provider, operation, request)
        if not isinstance(response, Mapping):
            raise ValueError("collector gate response must be a mapping")
        records = response.get("bars", response.get("items", response.get("records", ())))
        record_count = (
            len(records)
            if isinstance(records, Sequence) and not isinstance(records, str | bytes)
            else 0
        )
        return {
            "provider": provider,
            "operation": operation,
            "status": str(response.get("status", "ok")),
            "record_count": record_count,
            "latest_at": response.get("latest_at", response.get("as_of")),
        }


Collector = CollectorWorker
