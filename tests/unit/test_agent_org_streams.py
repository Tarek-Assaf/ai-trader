from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

import pytest

from trader.agent_org.interfaces import AgentBase, MessageEnvelope, ToolAllowList
from trader.agent_org.streams import RedisStreamsAdapter
from trader.agent_org.supervisor import AgentSupervisor


class Worker(AgentBase):
    name = "auditor"
    tools = ToolAllowList()

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        return {"msg_id": message.msg_id}


def envelope(*, msg_id: str = "m1", sender: str = "chief") -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id=msg_id,
        task_id="t1",
        **{"from": sender},
        to="auditor",
        priority="urgent",
        kind="task",
        created_at=now,
        deadline=now,
    )


class FakeRedis:
    def __init__(self) -> None:
        self.groups: list[tuple[str, str]] = []
        self.added: list[tuple[str, Mapping[str, str]]] = []
        self.acked: list[tuple[str, str]] = []
        self.reads: dict[str, list[tuple[str, list[tuple[str, dict[str, str]]]]]] = {}

    async def xgroup_create(
        self, name: str, groupname: str, id: str = "0", mkstream: bool = False
    ) -> None:
        self.groups.append((name, groupname))

    async def xadd(
        self, name: str, fields: Mapping[str, str], **kwargs: Any
    ) -> str:
        self.added.append((name, fields))
        return "1-0"

    async def xreadgroup(
        self,
        groupname: str,
        consumername: str,
        streams: Mapping[str, str],
        **kwargs: Any,
    ) -> list[tuple[str, list[tuple[str, dict[str, str]]]]]:
        stream = next(iter(streams))
        return self.reads.pop(stream, [])

    async def xack(self, name: str, groupname: str, *ids: str) -> int:
        self.acked.append((name, ids[0]))
        return 1


@pytest.mark.asyncio
async def test_publish_validates_route_and_serializes_envelope():
    fake = FakeRedis()
    supervisor = AgentSupervisor(Worker())
    adapter = RedisStreamsAdapter(fake, supervisor)

    message_id = await adapter.publish(envelope())

    assert message_id == "1-0"
    assert fake.added[0][0] == "agent:auditor:inbox:urgent"
    assert '"msg_id":"m1"' in fake.added[0][1]["message"]

    with pytest.raises(PermissionError, match="worker-to-worker"):
        await adapter.publish(envelope(sender="research"))


@pytest.mark.asyncio
async def test_consume_dispatches_and_acknowledges():
    fake = FakeRedis()
    seen: list[str] = []
    supervisor = AgentSupervisor(Worker())

    async def handle(message: MessageEnvelope) -> dict[str, bool]:
        seen.append(message.msg_id)
        return {"ok": True}

    supervisor.register(handle)
    supervisor.start()
    adapter = RedisStreamsAdapter(fake, supervisor)
    stream = "agent:auditor:inbox:urgent"
    fake.reads[stream] = [
        (
            stream,
            [
                (
                    "7-0",
                    {"message": envelope().model_dump_json(by_alias=True)},
                )
            ],
        )
    ]

    assert await adapter.consume_once() == 1
    assert seen == ["m1"]
    assert fake.acked == [(stream, "7-0")]
    assert fake.groups == [
        ("agent:auditor:inbox:urgent", "agent-workers"),
        ("agent:auditor:inbox:normal", "agent-workers"),
    ]


@pytest.mark.asyncio
async def test_failed_dispatch_dead_letters_after_bound():
    fake = FakeRedis()
    supervisor = AgentSupervisor(Worker())

    async def fail(message: MessageEnvelope) -> dict[str, bool]:
        raise RuntimeError("worker failed")

    supervisor.register(fail)
    supervisor.start()
    adapter = RedisStreamsAdapter(fake, supervisor, max_failures=2)
    stream = "agent:auditor:inbox:urgent"
    row = (stream, [("9-0", {"message": envelope().model_dump_json(by_alias=True)})])
    fake.reads[stream] = [row]
    assert await adapter.consume_once() == 0
    fake.reads[stream] = [row]
    assert await adapter.consume_once() == 0

    assert fake.added[-1][0] == f"{stream}:dead"
    assert fake.acked == [(stream, "9-0")]


@pytest.mark.asyncio
async def test_adapter_rejects_invalid_bounds():
    fake = FakeRedis()
    supervisor = AgentSupervisor(Worker())
    with pytest.raises(ValueError):
        RedisStreamsAdapter(fake, supervisor, block_ms=-1)
    with pytest.raises(ValueError):
        RedisStreamsAdapter(fake, supervisor, max_failures=0)
