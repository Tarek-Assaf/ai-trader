"""Training-only Tuner worker for the shadow agent organization.

The tuner may propose bounded parameter trials for an opaque candidate. It cannot
read the sealed holdout, write risk or gate settings, access broker code, or
approve a strategy.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, MessageEnvelope, ToolAllowList


class TunerWorker(AgentBase):
    """Return an opaque, training-only tuning proposal."""

    name = "tuner"
    tools = ToolAllowList(
        read=("lab.train.read", "run.diagnostics.read"),
        network=("api_gate.read",),
    )
    default_trial_budget = 40

    def __init__(self) -> None:
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("tuner tasks must come from chief")
        if message.kind not in {"task", "fix_request"}:
            raise ValueError("tuner accepts task or fix_request messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("tuner task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        candidate = message.payload.get("candidate")
        if not isinstance(candidate, Mapping):
            raise ValueError("tuner candidate must be a mapping")
        opaque_id = candidate.get("opaque_id")
        if not isinstance(opaque_id, str) or not opaque_id.strip():
            raise ValueError("tuner candidate requires an opaque_id")

        proposal = self.propose(
            opaque_id=opaque_id,
            params=message.payload.get("params", {}),
            trials=message.payload.get("trials", self.default_trial_budget),
            train_range=message.payload.get("train_range", "2020-2023"),
        )
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "proposal": proposal,
            "write_access": False,
            "holdout_access": False,
            "broker_access": False,
            "approval": "not_approved",
        }
        self._results[message.msg_id] = result
        return result

    @classmethod
    def propose(
        cls,
        *,
        opaque_id: str,
        params: Mapping[str, Any],
        trials: int = default_trial_budget,
        train_range: str = "2020-2023",
    ) -> Mapping[str, Any]:
        if not isinstance(opaque_id, str) or not opaque_id.strip():
            raise ValueError("opaque_id is required")
        if not isinstance(params, Mapping):
            raise ValueError("tuner params must be a mapping")
        if isinstance(trials, bool) or not isinstance(trials, int):
            raise ValueError("trials must be an integer")
        if trials < 1 or trials > cls.default_trial_budget:
            raise ValueError("trials exceed the per-idea training budget")
        if not isinstance(train_range, str) or not train_range.strip():
            raise ValueError("training range is required")
        lowered = train_range.casefold()
        if any(term in lowered for term in ("holdout", "test", "2024", "2025")):
            raise ValueError("tuner is limited to the training range")

        normalized_params = dict(params)
        fingerprint = {
            "opaque_id": opaque_id.strip(),
            "params": normalized_params,
            "trials": trials,
            "train_range": train_range.strip(),
        }
        proposal_id = (
            "tune-"
            + hashlib.sha256(
                json.dumps(fingerprint, sort_keys=True, default=str).encode()
            ).hexdigest()[:12]
        )
        return {
            "proposal_id": proposal_id,
            "opaque_id": opaque_id.strip(),
            "params": normalized_params,
            "trials": trials,
            "train_range": train_range.strip(),
            "status": "proposed",
            "multiple_testing_required": True,
            "holdout_access": False,
            "write_access": False,
            "broker_access": False,
        }
