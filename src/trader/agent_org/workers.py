"""Agent workers built on the transport-neutral organization interfaces.

Workers receive structured envelopes from the supervisor and use injected
read-only gates for external data.  They never receive broker credentials and
cannot send broker writes.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, MessageEnvelope, ToolAllowList


class MarketDataAnalystWorker(AgentBase):
    """Fetch one allow-listed market-data request through the API Gate.

    The worker is intentionally deterministic: it validates the envelope and
    delegates the provider/operation allow-list and secret handling to the
    injected ``GateClient``.  It accepts only Chief tasks and never touches a
    broker adapter or an order path.
    """

    name = "market_data"
    tools = ToolAllowList(read=("api_gate.read",))

    def __init__(self, gate: GateClient) -> None:
        self._gate = gate

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("market-data tasks must come from chief")
        if message.kind != "task":
            raise ValueError("market-data worker accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("market-data task deadline has passed")

        payload = message.payload
        provider = payload.get("provider")
        operation = payload.get("operation")
        request = payload.get("request", {})
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("market-data provider is required")
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("market-data operation is required")
        if not isinstance(request, Mapping):
            raise ValueError("market-data request must be a mapping")

        data = await self._gate.request(provider, operation, request)
        return {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "provider": provider.strip(),
            "operation": operation.strip(),
            "data": dict(data),
        }
