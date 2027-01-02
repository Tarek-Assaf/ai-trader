from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from trader.agent_org.gate_service import build_app, redact


def test_redact_hides_provider_secrets_and_bounds_text() -> None:
    value = redact({"api_key": "secret", "nested": {"password": "pw"}, "text": "x" * 9000})
    assert value["api_key"] == "<redacted>"
    assert value["nested"]["password"] == "<redacted>"
    assert value["text"].endswith("…<truncated>")


class _FakeLLM:
    roles = {
        "performance_analyst": "performance-tier",
        "discovery_researcher": "research-tier",
        "critic": "critic-tier",
    }
    tiers = {
        "performance-tier": SimpleNamespace(provider="gemini"),
        "research-tier": SimpleNamespace(provider="gemini"),
        "critic-tier": SimpleNamespace(provider="gemini"),
    }

    async def complete(self, role, messages, schema):  # noqa: ANN001
        del messages
        return SimpleNamespace(
            value=schema.model_validate({"result": {"role": role, "safe": True}}),
            model="test-model",
            fallback_used=False,
            cost_usd=0,
        )


def test_gate_allows_read_only_operation_and_returns_provenance() -> None:
    client = TestClient(build_app(_FakeLLM()))
    response = client.post(
        "/v1/complete",
        json={
            "agent": "performance",
            "operation": "trade_lesson",
            "payload": {"trade_id": "t-1", "api_key": "must-not-be-forwarded"},
            "corr_id": "corr-1",
            "account": "account-01",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["corr_id"] == "corr-1"
    assert body["provider"] == "gemini"
    assert body["result"]["safe"] is True


@pytest.mark.parametrize("operation", ["place_order", "risk_override"])
def test_gate_rejects_non_read_only_operations(operation: str) -> None:
    client = TestClient(build_app(_FakeLLM()))
    response = client.post(
        "/v1/complete",
        json={
            "agent": "auditor",
            "operation": operation,
            "payload": {},
            "corr_id": "corr-2",
        },
    )
    assert response.status_code in {400, 422}
