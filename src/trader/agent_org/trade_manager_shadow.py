"""Deterministic L0 Trade Manager shadow path.

The shadow manager evaluates a signal beside the existing hot path.  It emits
an auditable decision but has no broker, risk-config or order-writing access.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .interfaces import AgentBase, MessageEnvelope, StandingInstruction, ToolAllowList
from .standing_instructions import StandingInstructionCache


class TradeSignal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    account: str = Field(min_length=1)
    instrument: str = Field(min_length=1)
    session: str = Field(min_length=1)
    side: str
    size: float = Field(gt=0.0)
    entry: float = Field(gt=0.0)
    stop: float = Field(gt=0.0)

    @field_validator("side")
    @classmethod
    def valid_side(cls, value: str) -> str:
        if value not in {"buy", "sell"}:
            raise ValueError("side must be buy or sell")
        return value


class ShadowDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    account: str
    instrument: str
    mode: str
    size_factor: float = Field(ge=0.0, le=1.0)
    stop_policy: str
    reason: str
    si: StandingInstruction | None = None


class TradeManagerShadow:
    """Apply an SI without changing the real execution path."""

    def __init__(self, cache: StandingInstructionCache) -> None:
        self.cache = cache

    def decide(self, signal: TradeSignal, *, now: datetime | None = None) -> ShadowDecision:
        at = now or datetime.now(UTC)
        si = self.cache.get(signal.account, signal.instrument, signal.session, now=at)
        if si is None:
            return ShadowDecision(
                account=signal.account,
                instrument=signal.instrument,
                mode="allow",
                size_factor=1.0,
                stop_policy="as_signal",
                reason="no_active_si_fallback_to_current_rules",
            )
        return ShadowDecision(
            account=signal.account,
            instrument=signal.instrument,
            mode=si.mode,
            size_factor=si.size_factor,
            stop_policy=si.stop_policy,
            reason=si.reason or "standing_instruction",
            si=si,
        )


class TradeManagerShadowWorker(AgentBase):
    """Expose the Trade Manager decision path as a non-writing shadow worker.

    The worker accepts only Chief envelopes and evaluates a validated signal
    against the in-memory SI cache. It has no gate, broker, risk-config, or
    order-writing capability; the result is observability only.
    """

    name = "trade_manager"
    tools = ToolAllowList(read=("standing_instructions.read",))

    def __init__(self, manager: TradeManagerShadow | None = None) -> None:
        self._manager = manager or TradeManagerShadow(StandingInstructionCache())

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("trade-manager tasks must come from chief")
        if message.kind != "task":
            raise ValueError("trade-manager worker accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("trade-manager task deadline has passed")

        raw_signal = message.payload.get("signal")
        if not isinstance(raw_signal, Mapping):
            raise ValueError("trade-manager signal mapping is required")
        signal = TradeSignal.model_validate(raw_signal)
        decision = self._manager.decide(signal, now=message.created_at)
        return {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "account": decision.account,
            "instrument": decision.instrument,
            "mode": decision.mode,
            "size_factor": decision.size_factor,
            "stop_policy": decision.stop_policy,
            "reason": decision.reason,
            "decision": decision.model_dump(mode="json"),
            "evidence_ids": list(message.evidence_ids),
        }
