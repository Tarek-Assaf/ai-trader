from datetime import datetime, timezone

import pytest

from trader.agent_org.interfaces import AgentBase, MessageEnvelope, ToolAllowList
from trader.agent_org.supervisor import AgentSupervisor


class Worker(AgentBase):
    name = "auditor"
    tools = ToolAllowList()

    async def handle(self, message: MessageEnvelope):
        return {"msg_id": message.msg_id}


def envelope(msg_id="m1"):
    now = datetime.now(timezone.utc)
    return MessageEnvelope(
        msg_id=msg_id,
        task_id="t1",
        **{"from": "chief"},
        to="auditor",
        priority="urgent",
        kind="task",
        created_at=now,
        deadline=now,
    )


@pytest.mark.asyncio
async def test_supervisor_rejects_worker_to_worker_route():
    supervisor = AgentSupervisor(Worker())
    supervisor.register(lambda message: Worker().handle(message))
    supervisor.start()
    with pytest.raises(PermissionError):
        await supervisor.dispatch("agent:other:inbox:normal", envelope())


@pytest.mark.asyncio
async def test_supervisor_is_idempotent_by_message_id():
    seen = []

    async def handle(message):
        seen.append(message.msg_id)
        return {"ok": True}

    supervisor = AgentSupervisor(Worker())
    supervisor.register(handle)
    supervisor.start()
    stream = "agent:auditor:inbox:urgent"
    assert (await supervisor.dispatch(stream, envelope()))["status"] == "processed"
    assert (await supervisor.dispatch(stream, envelope()))["status"] == "duplicate"
    assert seen == ["m1"]


@pytest.mark.asyncio
async def test_supervisor_requires_lifecycle_and_recipient():
    supervisor = AgentSupervisor(Worker())
    with pytest.raises(RuntimeError):
        await supervisor.dispatch("agent:auditor:inbox:urgent", envelope())
    supervisor.register(lambda message: Worker().handle(message))
    supervisor.start()
    wrong = envelope()
    wrong = wrong.model_copy(update={"to": "chief"})
    with pytest.raises(PermissionError):
        await supervisor.dispatch("agent:auditor:inbox:urgent", wrong)
