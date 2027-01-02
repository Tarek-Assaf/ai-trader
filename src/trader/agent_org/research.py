"""Read-only Research worker for the shadow agent organization.

Research proposes untuned strategy definitions from training data and lessons.
It cannot read the sealed holdout, grade candidates, tune parameters, or change
risk, gates or execution.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, LLMGateClient, MessageEnvelope, ToolAllowList


class ResearchWorker(AgentBase):
    """Create a bounded, opaque research candidate through read-only gates."""

    name = "research"
    tools = ToolAllowList(
        read=("lake.train.read", "lessons.read", "web_gate.read"),
        network=("api_gate.read", "web_gate.read"),
    )

    def __init__(self, gate: GateClient, llm_gate: LLMGateClient | None = None) -> None:
        self._gate = gate
        self._llm_gate = llm_gate
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("research tasks must come from chief")
        if message.kind != "task":
            raise ValueError("research accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("research task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        payload = message.payload
        definition = payload.get("definition")
        if definition is None:
            definition = {
                "hypothesis": payload.get("hypothesis", ""),
                "rules": payload.get("rules", ()),
                "data_needed": payload.get("data_needed", ()),
                "train_range": payload.get("train_range", "2020-2023"),
            }
        if not isinstance(definition, Mapping):
            raise ValueError("research definition must be a mapping")
        candidate = self.propose(definition)
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "candidate": candidate,
            "evidence_ids": tuple(message.evidence_ids),
            "write_access": False,
            "holdout_access": False,
            "tuning": False,
        }
        if self._llm_gate is not None:
            try:
                result = {
                    **result,
                    "llm_review": await self._llm_gate.complete(
                        agent="research",
                        operation="candidate_review",
                        payload={"candidate": candidate, "evidence_ids": message.evidence_ids},
                        corr_id=message.msg_id,
                        cycle_id=message.task_id,
                    ),
                }
            except Exception:  # noqa: BLE001 - deterministic candidate remains authoritative
                pass
        self._results[message.msg_id] = result
        return result

    @staticmethod
    def propose(definition: Mapping[str, Any]) -> Mapping[str, Any]:
        hypothesis = definition.get("hypothesis")
        rules = definition.get("rules", ())
        data_needed = definition.get("data_needed", ())
        train_range = definition.get("train_range", "2020-2023")
        if not isinstance(hypothesis, str) or not hypothesis.strip():
            raise ValueError("research hypothesis is required")
        if not isinstance(rules, tuple | list) or not rules:
            raise ValueError("research rules are required")
        if any(not isinstance(rule, str) or not rule.strip() for rule in rules):
            raise ValueError("research rules must be non-empty strings")
        if not isinstance(data_needed, tuple | list):
            raise ValueError("research data_needed must be a sequence")
        if any(not isinstance(item, str) or not item.strip() for item in data_needed):
            raise ValueError("research data_needed must contain strings")
        if not isinstance(train_range, str) or not train_range.strip():
            raise ValueError("research train_range is required")
        lowered = train_range.casefold()
        if any(term in lowered for term in ("holdout", "test", "2024", "2025")):
            raise ValueError("research is limited to the training range")
        normalized = {
            "hypothesis": hypothesis.strip(),
            "rules": tuple(rule.strip() for rule in rules),
            "data_needed": tuple(item.strip() for item in data_needed),
            "train_range": train_range.strip(),
        }
        opaque_id = (
            "strat-"
            + hashlib.sha256(json.dumps(normalized, sort_keys=True).encode()).hexdigest()[:12]
        )
        return {
            "opaque_id": opaque_id,
            **normalized,
            "status": "candidate",
            "tuned": False,
            "audited": False,
        }
