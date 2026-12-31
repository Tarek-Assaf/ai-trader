"""Hub-and-spoke route policy for agent messages.

The bus is deliberately transport-neutral. Redis Streams remains the transport;
this layer rejects worker-to-worker routes and emits a redacted audit event for
accepted and rejected attempts.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from .audit import AuditSink, audit_event
from .interfaces import MessageEnvelope

AuditCallback = Callable[[Any], Awaitable[None]]


def route_allowed(sender: str, recipient: str) -> bool:
    """Return whether a hub-and-spoke route is permitted by the spec."""

    if sender == "chief":
        return recipient not in {"chief", "owner"}
    if recipient == "chief":
        return sender not in {"chief", "owner"}
    return (sender, recipient) in {("auditor", "owner"), ("ops", "owner")}


class AgentBus:
    """Validate envelopes before handing them to a transport publisher."""

    def __init__(self, *, audit: AuditSink | None = None) -> None:
        self.audit = audit

    async def validate(self, message: MessageEnvelope) -> MessageEnvelope:
        sender = message.from_agent
        if not route_allowed(sender, message.to):
            if self.audit is not None:
                await self.audit.append(
                    audit_event(
                        message.msg_id,
                        message.task_id,
                        sender,
                        "route_rejected",
                        recipient=message.to,
                    )
                )
            raise PermissionError(f"route rejected: {sender} -> {message.to}")
        if self.audit is not None:
            await self.audit.append(
                audit_event(
                    message.msg_id, message.task_id, sender, "route_accepted", recipient=message.to
                )
            )
        return message
