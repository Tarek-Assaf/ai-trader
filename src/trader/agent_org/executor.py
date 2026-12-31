"""Single-sender Executor contract for the agent organization.

The Executor is the only component allowed to receive a broker writer.  This
module contains no broker adapter or credentials; production wiring injects the
existing code-floor-checked writer.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any, Protocol

from .interfaces import AgentBase, MessageEnvelope, ToolAllowList
from .owner_grammar import OwnerOrder


class BrokerWriter(Protocol):
    async def submit(self, order: OwnerOrder) -> str:
        """Submit one already-validated order and return a broker reference."""


class Executor(AgentBase):
    """Serialize all broker writes behind one sender and cache message results."""

    name = "executor"
    tools = ToolAllowList(write=("broker.submit",))

    def __init__(self, writer: BrokerWriter) -> None:
        self._writer = writer
        self._lock = asyncio.Lock()
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match executor")
        if message.from_agent not in {"chief", "trade_manager"}:
            raise PermissionError("only Chief or Trade Manager may submit executor tasks")
        if message.kind != "task":
            raise ValueError("executor accepts task messages only")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        raw_order = message.payload.get("order")
        if not isinstance(raw_order, Mapping):
            raise ValueError("executor task requires an order mapping")
        order = OwnerOrder.model_validate(raw_order)
        async with self._lock:
            if message.msg_id in self._results:
                return self._results[message.msg_id]
            broker_ref = await self._writer.submit(order)
            result: Mapping[str, Any] = {
                "msg_id": message.msg_id,
                "task_id": message.task_id,
                "broker_ref": broker_ref,
                "account": order.account,
                "instrument": order.instrument,
            }
            self._results[message.msg_id] = result
            return result
