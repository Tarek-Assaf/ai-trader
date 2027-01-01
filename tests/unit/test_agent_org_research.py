from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.research import ResearchWorker


class FakeGate:
    async def request(self, provider: str, operation: str, payload: Mapping[str, object]):
        return {"provider": provider, "operation": operation, "payload": payload}


def message(payload: Mapping[str, object]) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m-research",
        task_id="task-t418-research",
        **{"from": "chief"},
        to="research",
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload,
    )


def test_research_propose_is_opaque_and_training_only():
    candidate = ResearchWorker.propose(
        {
            "hypothesis": "VWAP reversion after a low-volume impulse",
            "rules": ["close below vwap", "next bar closes above vwap"],
            "data_needed": ["bars", "volume"],
            "train_range": "2020-2023",
        }
    )

    assert candidate["opaque_id"].startswith("strat-")
    assert len(candidate["opaque_id"]) == len("strat-") + 12
    assert candidate["status"] == "candidate"
    assert candidate["tuned"] is False
    assert candidate["audited"] is False


@pytest.mark.parametrize(
    "definition",
    [
        {"hypothesis": "", "rules": ["rule"]},
        {"hypothesis": "idea", "rules": []},
        {"hypothesis": "idea", "rules": ["rule"], "train_range": "holdout-2024"},
    ],
)
def test_research_rejects_invalid_or_holdout_definitions(definition):
    with pytest.raises(ValueError):
        ResearchWorker.propose(definition)


@pytest.mark.asyncio
async def test_research_worker_returns_idempotent_shadow_result():
    worker = ResearchWorker(FakeGate())
    payload = {
        "hypothesis": "breakout",
        "rules": ["close above range"],
        "data_needed": ["bars"],
    }

    first = await worker.handle(message(payload))
    second = await worker.handle(message(payload))

    assert first == second
    assert first["candidate"]["train_range"] == "2020-2023"
    assert first["holdout_access"] is False
    assert first["write_access"] is False
