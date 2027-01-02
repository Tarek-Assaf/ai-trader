"""Shared contracts for the agent-organization foundation.

This module is deliberately transport- and broker-neutral. It defines the
validated envelope and the small interfaces used by the supervisor, gates and
workers; the hot path and broker adapters remain outside this package.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from datetime import datetime
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StreamNames:
    """Canonical Redis stream names; workers may only use their own inbox."""

    CHIEF_URGENT = "agent:chief:inbox:urgent"
    CHIEF_NORMAL = "agent:chief:inbox:normal"

    @staticmethod
    def inbox(agent: str, priority: str = "normal") -> str:
        if not agent or any(ch in agent for ch in ":/ "):
            raise ValueError("invalid agent name")
        if priority not in {"urgent", "normal"}:
            raise ValueError("priority must be urgent or normal")
        return f"agent:{agent}:inbox:{priority}"


class MessageEnvelope(BaseModel):
    """Validated, auditable worker message."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    msg_id: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    from_agent: str = Field(alias="from", min_length=1)
    to: str = Field(min_length=1)
    priority: str
    kind: str
    created_at: datetime
    deadline: datetime
    payload: Mapping[str, Any] = Field(default_factory=dict)
    evidence_ids: tuple[str, ...] = ()
    opaque: bool = True

    @field_validator("priority")
    @classmethod
    def valid_priority(cls, value: str) -> str:
        if value not in {"urgent", "normal"}:
            raise ValueError("invalid priority")
        return value

    @field_validator("kind")
    @classmethod
    def valid_kind(cls, value: str) -> str:
        if value not in {"task", "result", "fix_request", "alert", "question"}:
            raise ValueError("invalid message kind")
        return value


class ToolAllowList(BaseModel):
    """Agent tools are explicit capabilities, never arbitrary callables."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    read: tuple[str, ...] = ()
    write: tuple[str, ...] = ()
    network: tuple[str, ...] = ()

    @field_validator("write")
    @classmethod
    def forbid_risk_writes(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        forbidden = {"config/risk.yaml", "config/strategy_lab.yaml"}
        if forbidden.intersection(values):
            raise ValueError("agents cannot write risk or strategy-lab config")
        return values


class StandingInstruction(BaseModel):
    """Cached SI contract used by Trade Manager and Risk Guardian."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    account: str
    instrument: str
    session: str
    valid_from: datetime
    valid_until: datetime
    mode: str
    size_factor: float = Field(ge=0.0, le=1.0)
    stop_policy: str
    tp_policy: str
    manage_plan: str
    reason: str = ""
    evidence_ids: tuple[str, ...] = ()
    set_by: str

    @field_validator("mode")
    @classmethod
    def valid_mode(cls, value: str) -> str:
        if value not in {"allow", "block", "ask"}:
            raise ValueError("invalid SI mode")
        return value


class EvidencePackage(BaseModel):
    """Opaque evidence reference passed between agents and gates."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_id: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    created_at: datetime
    paths: tuple[str, ...] = ()
    checksums: Mapping[str, str] = Field(default_factory=dict)
    summary: str = ""
    redacted: bool = True


class GateClient(Protocol):
    """Only gates may perform external reads; agents receive structured data."""

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> Mapping[str, Any]: ...


class LLMGateClient(Protocol):
    """Internal-only background LLM client; never a broker or risk interface."""

    async def complete(
        self,
        *,
        agent: str,
        operation: str,
        payload: Mapping[str, Any],
        corr_id: str,
        account: str | None = None,
        cycle_id: str | None = None,
    ) -> Mapping[str, Any]: ...


class AgentBase(ABC):
    """Minimal worker contract for supervisor lifecycle and idempotency."""

    name: str
    tools: ToolAllowList

    @abstractmethod
    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        """Handle one envelope; implementations must be idempotent by msg_id."""

    def inbox(self, priority: str = "normal") -> str:
        return StreamNames.inbox(self.name, priority)
