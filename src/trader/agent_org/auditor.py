"""Blind, deterministic Auditor worker for strategy evidence packages.

The worker only sees an opaque candidate id and redacted check evidence.  It
cannot approve trades, alter gates, or access broker/risk controls.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .interfaces import AgentBase, LLMGateClient, MessageEnvelope, ToolAllowList

_REQUIRED_CHECKS = (
    "look_ahead_bias",
    "data_leakage",
    "realistic_costs_x1_5",
    "realistic_costs_x2",
    "sample_size",
    "multiple_testing_correction",
    "walk_forward_stability",
    "matched_random_control",
    "regime_dependence",
    "drawdown_and_loss_streaks",
    "claims_consistent",
    "better_than_current_best",
    "reproducible",
)
_BLIND_FIELDS = {
    "proposer",
    "agent",
    "agent_name",
    "strategy_name",
    "source",
    "prior_verdict",
    "author",
    "owner",
}


class AuditCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    passed: bool
    reason: str = Field(min_length=1)


class AuditScorecard(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    candidate_id: str = Field(min_length=1)
    verdict: Literal["pass_to_gate", "fix_requested", "reject"]
    checks: Mapping[str, AuditCheck]
    failed_checks: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()


class AuditorWorker(AgentBase):
    """Review an opaque evidence package without seeing its provenance."""

    name = "auditor"
    tools = ToolAllowList(read=("evidence.read",))

    def __init__(self, llm_gate: LLMGateClient | None = None) -> None:
        self._llm_gate = llm_gate

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("auditor tasks must come from chief")
        if message.kind != "task":
            raise ValueError("auditor accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("auditor task deadline has passed")

        payload = message.payload
        candidate_id = payload.get("candidate_id")
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise ValueError("opaque candidate_id is required")
        if any(key in payload for key in _BLIND_FIELDS):
            raise PermissionError("blind auditor payload contains provenance")
        raw_checks = payload.get("checks")
        if not isinstance(raw_checks, Mapping):
            raise ValueError("redacted checks mapping is required")

        checks: dict[str, AuditCheck] = {}
        missing: list[str] = []
        for name in _REQUIRED_CHECKS:
            raw = raw_checks.get(name)
            if not isinstance(raw, Mapping):
                missing.append(name)
                continue
            try:
                checks[name] = AuditCheck.model_validate(raw)
            except Exception as exc:
                raise ValueError(f"invalid audit check {name}: {exc}") from exc

        failed = [name for name, check in checks.items() if not check.passed]
        failed.extend(missing)
        # Leakage/look-ahead failures are disqualifying; other failures request
        # exact fixes before the candidate can reach a code gate.
        verdict: Literal["pass_to_gate", "fix_requested", "reject"]
        if any(name in failed for name in ("look_ahead_bias", "data_leakage")):
            verdict = "reject"
        elif failed:
            verdict = "fix_requested"
        else:
            verdict = "pass_to_gate"

        scorecard = AuditScorecard(
            candidate_id=candidate_id.strip(),
            verdict=verdict,
            checks=checks,
            failed_checks=tuple(dict.fromkeys(failed)),
            evidence_ids=message.evidence_ids,
        )
        result: dict[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "candidate_id": scorecard.candidate_id,
            "verdict": scorecard.verdict,
            "failed_checks": list(scorecard.failed_checks),
            "scorecard": scorecard.model_dump(mode="json"),
        }
        if self._llm_gate is not None:
            try:
                result["llm_commentary"] = await self._llm_gate.complete(
                    agent="auditor",
                    operation="scorecard_commentary",
                    payload={
                        "candidate_id": scorecard.candidate_id,
                        "verdict": scorecard.verdict,
                        "failed_checks": scorecard.failed_checks,
                    },
                    corr_id=message.msg_id,
                    cycle_id=message.task_id,
                )
            except Exception:  # noqa: BLE001 - deterministic scorecard remains authoritative
                pass
        return result
