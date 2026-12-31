"""Append-only, redacted audit records for the agent bus."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from .redaction import redact


@dataclass(frozen=True)
class AuditEvent:
    msg_id: str
    task_id: str
    actor: str
    action: str
    created_at: datetime
    details: Mapping[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "msg_id": self.msg_id,
            "task_id": self.task_id,
            "actor": self.actor,
            "action": self.action,
            "created_at": self.created_at.isoformat(),
            "details": redact(self.details),
        }


class AuditSink(Protocol):
    async def append(self, event: AuditEvent) -> None: ...


class InMemoryAuditSink:
    """Small test/runtime sink; production persistence can implement AuditSink."""

    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    async def append(self, event: AuditEvent) -> None:
        self.events.append(
            AuditEvent(
                msg_id=event.msg_id,
                task_id=event.task_id,
                actor=event.actor,
                action=event.action,
                created_at=event.created_at,
                details=redact(event.details),
            )
        )


def audit_event(msg_id: str, task_id: str, actor: str, action: str, **details: Any) -> AuditEvent:
    return AuditEvent(
        msg_id=msg_id,
        task_id=task_id,
        actor=actor,
        action=action,
        created_at=datetime.now(UTC),
        details=details,
    )
