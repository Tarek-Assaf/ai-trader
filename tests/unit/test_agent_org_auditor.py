from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.auditor import _REQUIRED_CHECKS, AuditorWorker
from trader.agent_org.interfaces import MessageEnvelope


def envelope(payload: dict[str, object]) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="msg-1",
        task_id="task-1",
        **{"from": "chief"},
        to="auditor",
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload,
        evidence_ids=("evidence-1",),
    )


def checks(*, failed: str | None = None) -> dict[str, dict[str, object]]:
    return {
        name: {"passed": name != failed, "reason": "checked"}
        for name in _REQUIRED_CHECKS
    }


def test_all_checks_pass_to_gate() -> None:
    result = __import__("asyncio").run(
        AuditorWorker().handle(envelope({"candidate_id": "candidate-1", "checks": checks()}))
    )
    assert result["verdict"] == "pass_to_gate"
    assert result["failed_checks"] == []


def test_missing_check_requests_fix() -> None:
    values = checks()
    values.pop("sample_size")
    result = __import__("asyncio").run(
        AuditorWorker().handle(envelope({"candidate_id": "candidate-1", "checks": values}))
    )
    assert result["verdict"] == "fix_requested"
    assert "sample_size" in result["failed_checks"]


def test_leakage_failure_rejects() -> None:
    result = __import__("asyncio").run(
        AuditorWorker().handle(
            envelope({"candidate_id": "candidate-1", "checks": checks(failed="data_leakage")})
        )
    )
    assert result["verdict"] == "reject"
    assert result["failed_checks"] == ["data_leakage"]


def test_provenance_is_rejected() -> None:
    with pytest.raises(PermissionError):
        __import__("asyncio").run(
            AuditorWorker().handle(
                envelope(
                    {
                        "candidate_id": "candidate-1",
                        "checks": checks(),
                        "strategy_name": "must-not-be-visible",
                    }
                )
            )
        )


def test_non_chief_cannot_submit_audit() -> None:
    message = envelope({"candidate_id": "candidate-1", "checks": checks()}).model_copy(
        update={"from_agent": "worker"}
    )
    with pytest.raises(PermissionError):
        __import__("asyncio").run(AuditorWorker().handle(message))
