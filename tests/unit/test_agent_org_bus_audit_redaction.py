from datetime import UTC, datetime

import pytest

from trader.agent_org.audit import InMemoryAuditSink, audit_event
from trader.agent_org.bus import AgentBus, route_allowed
from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.redaction import redact


def envelope(sender: str = "chief", recipient: str = "auditor") -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m1",
        task_id="t1",
        **{"from": sender},
        to=recipient,
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now,
        payload={"token": "do-not-leak", "value": 3},
    )


def test_hub_and_spoke_routes_reject_worker_to_worker():
    assert route_allowed("chief", "auditor")
    assert route_allowed("auditor", "chief")
    assert route_allowed("auditor", "owner")
    assert not route_allowed("auditor", "research")
    assert not route_allowed("chief", "chief")


@pytest.mark.asyncio
async def test_bus_audits_and_rejects_route():
    sink = InMemoryAuditSink()
    bus = AgentBus(audit=sink)
    await bus.validate(envelope())
    assert sink.events[-1].action == "route_accepted"
    with pytest.raises(PermissionError):
        await bus.validate(envelope("research", "auditor"))
    assert sink.events[-1].action == "route_rejected"


def test_redaction_is_recursive_and_does_not_mutate_input():
    source = {"API_KEY": "secret", "nested": [{"password": "pw", "ok": 1}]}
    result = redact(source)
    assert result == {"API_KEY": "[REDACTED]", "nested": [{"password": "[REDACTED]", "ok": 1}]}
    assert source["API_KEY"] == "secret"


@pytest.mark.asyncio
async def test_audit_sink_redacts_details():
    sink = InMemoryAuditSink()
    await sink.append(audit_event("m", "t", "chief", "test", authorization="secret"))
    assert sink.events[0].as_dict()["details"]["authorization"] == "[REDACTED]"
