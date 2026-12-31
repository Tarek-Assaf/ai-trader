import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from trader.agent_org.executor import Executor
from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.owner_grammar import OwnerOrder, parse_owner_order

NOW = datetime(2026, 12, 31, 10, tzinfo=UTC)


class Writer:
    def __init__(self) -> None:
        self.active = 0
        self.max_active = 0
        self.calls = 0

    async def submit(self, order: object) -> str:
        self.calls += 1
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0)
        self.active -= 1
        return f"deal-{self.calls}"


def message(msg_id: str, *, sender: str = "chief", order: object | None = None) -> MessageEnvelope:
    return MessageEnvelope(
        msg_id=msg_id,
        task_id=f"task-{msg_id}",
        **{"from": sender},
        to="executor",
        priority="urgent",
        kind="task",
        created_at=NOW,
        deadline=NOW + timedelta(minutes=1),
        payload={
            "order": order
            or parse_owner_order("BUY US100 account=02 size=1 stop=25822.6").model_dump()
        },
    )


def test_owner_grammar_requires_an_explicit_stop() -> None:
    with pytest.raises(ValueError):
        parse_owner_order("BUY US100 account=02 size=1")


def test_executor_accepts_only_authorized_senders() -> None:
    async def run() -> None:
        with pytest.raises(PermissionError):
            await Executor(Writer()).handle(message("m1", sender="research"))

    asyncio.run(run())


def test_executor_serializes_writes_and_is_idempotent() -> None:
    async def run() -> None:
        writer = Writer()
        executor = Executor(writer)
        first, second = await asyncio.gather(
            executor.handle(message("m1")),
            executor.handle(message("m2")),
        )
        assert first["broker_ref"] != second["broker_ref"]
        assert writer.calls == 2
        assert writer.max_active == 1
        again = await executor.handle(message("m1"))
        assert again == first
        assert writer.calls == 2

    asyncio.run(run())


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("size", float("inf")),
        ("stop", float("nan")),
        ("take_profits", (float("-inf"),)),
    ],
)
def test_owner_order_rejects_non_finite_numbers(field: str, value: object) -> None:
    payload: dict[str, object] = {
        "account": "01",
        "instrument": "US100",
        "side": "buy",
        "size": 1.0,
        "stop": 100.0,
        "take_profits": (),
    }
    payload[field] = value
    with pytest.raises(ValidationError):
        OwnerOrder(**payload)
