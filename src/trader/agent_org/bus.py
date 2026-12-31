"""Hub-and-spoke route policy for agent messages.

The bus is deliberately transport-neutral. Redis Streams remains the transport;
this layer rejects worker-to-worker routes and emits a redacted audit event for
accepted and rejected attempts.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import date, datetime, timezone
from typing import Any

from .agent_config import AgentConfig, AgentsConfig
from .audit import AuditSink, audit_event
from .interfaces import MessageEnvelope

AuditCallback = Callable[[Any], Awaitable[None]]


class BudgetExceeded(PermissionError):
    """An agent profile's daily call or token allowance was exhausted."""


class _DailyBudget:
    def __init__(self, profile: AgentConfig) -> None:
        self.profile = profile
        self.day: date | None = None
        self.calls = 0
        self.tokens = 0

    def reserve(self, *, now: datetime, tokens: int) -> None:
        current_day = now.astimezone(timezone.utc).date()
        if self.day != current_day:
            self.day = current_day
            self.calls = 0
            self.tokens = 0
        if tokens < 0:
            raise ValueError("token count must be non-negative")
        if self.profile.calls_per_day and self.calls + 1 > self.profile.calls_per_day:
            raise BudgetExceeded(f"daily call budget exhausted for {self.profile.name}")
        if self.profile.tokens_per_day and self.tokens + tokens > self.profile.tokens_per_day:
            raise BudgetExceeded(f"daily token budget exhausted for {self.profile.name}")
        self.calls += 1
        self.tokens += tokens


def route_allowed(sender: str, recipient: str) -> bool:
    """Return whether a hub-and-spoke route is permitted by the spec."""

    if sender == "chief":
        return recipient not in {"chief", "owner"}
    if recipient == "chief":
        return sender not in {"chief", "owner"}
    return (sender, recipient) in {("auditor", "owner"), ("ops", "owner")}


class AgentBus:
    """Validate envelopes before handing them to a transport publisher."""

    def __init__(
        self,
        *,
        audit: AuditSink | None = None,
        profiles: AgentsConfig | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.audit = audit
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._budgets = {
            profile.name: _DailyBudget(profile)
            for profile in (profiles.agents if profiles is not None else ())
        }

    @classmethod
    def from_profiles(
        cls,
        profiles: AgentsConfig,
        *,
        audit: AuditSink | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> "AgentBus":
        return cls(audit=audit, profiles=profiles, clock=clock)

    async def validate(self, message: MessageEnvelope, *, token_count: int = 0) -> MessageEnvelope:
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
        budget = self._budgets.get(sender)
        if budget is not None:
            try:
                budget.reserve(now=self._clock(), tokens=token_count)
            except BudgetExceeded:
                if self.audit is not None:
                    await self.audit.append(
                        audit_event(
                            message.msg_id,
                            message.task_id,
                            sender,
                            "budget_rejected",
                            recipient=message.to,
                        )
                    )
                raise
        if self.audit is not None:
            await self.audit.append(
                audit_event(
                    message.msg_id, message.task_id, sender, "route_accepted", recipient=message.to
                )
            )
        return message
