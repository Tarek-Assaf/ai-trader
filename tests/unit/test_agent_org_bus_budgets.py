from datetime import datetime, timezone

import pytest

from trader.agent_org.agent_config import AgentConfig, AgentsConfig
from trader.agent_org.bus import AgentBus, BudgetExceeded
from trader.agent_org.interfaces import MessageEnvelope


def _message(msg_id: str = "m1") -> MessageEnvelope:
    now = datetime.now(timezone.utc)
    return MessageEnvelope(
        msg_id=msg_id,
        task_id="t1",
        **{"from": "chief"},
        to="auditor",
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now,
    )


def test_bus_enforces_calls_and_tokens_per_utc_day() -> None:
    now = [datetime(2026, 12, 31, 10, tzinfo=timezone.utc)]
    profiles = AgentsConfig(
        agents=(
            AgentConfig(name="chief", calls_per_day=2, tokens_per_day=5),
        )
    )
    bus = AgentBus.from_profiles(profiles, clock=lambda: now[0])

    import asyncio

    asyncio.run(bus.validate(_message("m1"), token_count=3))
    asyncio.run(bus.validate(_message("m2"), token_count=2))
    with pytest.raises(BudgetExceeded):
        asyncio.run(bus.validate(_message("m3"), token_count=0))


def test_budget_resets_at_utc_midnight() -> None:
    now = [datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)]
    profiles = AgentsConfig(agents=(AgentConfig(name="chief", calls_per_day=1),))
    bus = AgentBus.from_profiles(profiles, clock=lambda: now[0])

    import asyncio

    asyncio.run(bus.validate(_message("m1")))
    now[0] = datetime(2027, 1, 1, 0, 1, tzinfo=timezone.utc)
    asyncio.run(bus.validate(_message("m2")))


def test_unprofiled_bus_preserves_existing_behavior() -> None:
    import asyncio

    asyncio.run(AgentBus().validate(_message()))
