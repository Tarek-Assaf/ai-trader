from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from trader.agent_org.interfaces import AgentBase, MessageEnvelope, StreamNames, ToolAllowList


def envelope(**overrides):
    value = {
        "msg_id": "m1",
        "task_id": "t1",
        "from": "chief",
        "to": "auditor",
        "priority": "urgent",
        "kind": "task",
        "created_at": datetime.now(timezone.utc),
        "deadline": datetime.now(timezone.utc),
    }
    value.update(overrides)
    return value


def test_envelope_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        MessageEnvelope(**envelope(extra_field=True))


def test_envelope_allows_only_known_priority_and_kind():
    with pytest.raises(ValidationError):
        MessageEnvelope(**envelope(priority="later"))
    with pytest.raises(ValidationError):
        MessageEnvelope(**envelope(kind="broker_order"))


def test_stream_names_are_hub_and_spoke():
    assert StreamNames.inbox("auditor", "urgent") == "agent:auditor:inbox:urgent"
    with pytest.raises(ValueError):
        StreamNames.inbox("worker:other")
    with pytest.raises(ValueError):
        StreamNames.inbox("worker", "broadcast")


def test_agents_cannot_write_risk_or_strategy_lab_config():
    with pytest.raises(ValidationError):
        ToolAllowList(write=("config/risk.yaml",))
    with pytest.raises(ValidationError):
        ToolAllowList(write=("config/strategy_lab.yaml",))


def test_agent_base_has_no_broker_sender_contract():
    assert "send_order" not in AgentBase.__dict__
