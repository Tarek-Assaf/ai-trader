"""Small supervisor skeleton for the agent-organization foundation.

It is intentionally transport-neutral: a future Redis Streams adapter can feed
the supervisor with a stream name and a validated envelope. The supervisor
enforces own-inbox routing and message-id idempotency before invoking workers.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from .interfaces import AgentBase, MessageEnvelope, StreamNames

Handler = Callable[[MessageEnvelope], Awaitable[dict[str, Any]]]


@dataclass
class AgentSupervisor:
    """Lifecycle and routing guard for one agent worker."""

    agent: AgentBase
    _handler: Handler | None = field(default=None, init=False)
    _seen: set[str] = field(default_factory=set, init=False)
    running: bool = field(default=False, init=False)

    def register(self, handler: Handler) -> None:
        if self._handler is not None:
            raise RuntimeError("handler already registered")
        self._handler = handler

    def start(self) -> None:
        if self._handler is None:
            raise RuntimeError("register a handler before starting")
        self.running = True

    async def stop(self) -> None:
        self.running = False

    def own_stream(self, stream: str) -> bool:
        return stream in {
            StreamNames.inbox(self.agent.name, "urgent"),
            StreamNames.inbox(self.agent.name, "normal"),
        }

    async def dispatch(self, stream: str, message: MessageEnvelope) -> dict[str, Any]:
        if not self.running:
            raise RuntimeError("supervisor is not running")
        if not self.own_stream(stream):
            raise PermissionError("worker-to-worker route rejected")
        if message.to != self.agent.name:
            raise PermissionError("message recipient does not match worker")
        if message.msg_id in self._seen:
            return {"status": "duplicate", "msg_id": message.msg_id}
        assert self._handler is not None
        result = await self._handler(message)
        self._seen.add(message.msg_id)
        return {"status": "processed", "msg_id": message.msg_id, "result": result}
