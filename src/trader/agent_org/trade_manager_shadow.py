"""Deterministic L0 Trade Manager shadow path.

The shadow manager evaluates a signal beside the existing hot path.  It emits
an auditable decision but has no broker, risk-config or order-writing access.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .interfaces import StandingInstruction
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
