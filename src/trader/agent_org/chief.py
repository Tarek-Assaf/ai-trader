"""Shadow-only Chief task planner.

The Chief creates validated work envelopes for workers.  It does not call a
broker, gates, risk files, or the execution path; publication is left to the
existing bus/stream adapters.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from .interfaces import MessageEnvelope

_WORKERS = frozenset(
    {
        "auditor",
        "collector",
        "data_steward",
        "market_data",
        "ops",
        "performance",
        "research",
        "trade_manager",
        "tuner",
    }
)


class ChiefPlanner:
    """Bounded, idempotent task planner for the hub side of the bus."""

    def __init__(self, *, max_pending: int = 256) -> None:
        if max_pending < 1:
            raise ValueError("max_pending must be positive")
        self.max_pending = max_pending
        self._pending: dict[str, MessageEnvelope] = {}

    def plan(
        self,
        *,
        task_id: str,
        worker: str,
        payload: Mapping[str, Any] | None = None,
        priority: str = "normal",
        deadline: datetime | None = None,
        now: datetime | None = None,
    ) -> MessageEnvelope:
        if not task_id:
            raise ValueError("task_id is required")
        if worker not in _WORKERS:
            raise PermissionError(f"unknown or non-worker target: {worker}")
        if task_id in self._pending:
            return self._pending[task_id]
        if len(self._pending) >= self.max_pending:
            raise MemoryError("chief pending task limit reached")
        created = now or datetime.now(UTC)
        if created.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        due = deadline or created + timedelta(minutes=10)
        if due.tzinfo is None or due <= created:
            raise ValueError("deadline must be timezone-aware and after now")
        envelope = MessageEnvelope.model_validate(
            {
                "msg_id": f"chief:{task_id}",
                "task_id": task_id,
                "from": "chief",
                "to": worker,
                "priority": priority,
                "kind": "task",
                "created_at": created,
                "deadline": due,
                "payload": dict(payload or {}),
            }
        )
        self._pending[task_id] = envelope
        return envelope

    def complete(self, task_id: str) -> bool:
        return self._pending.pop(task_id, None) is not None

    def pending(self) -> tuple[MessageEnvelope, ...]:
        return tuple(self._pending.values())
