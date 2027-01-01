from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.interfaces import MessageEnvelope
from trader.agent_org.tuner import TunerWorker


def message(payload: Mapping[str, object]) -> MessageEnvelope:
    now = datetime.now(UTC)
    return MessageEnvelope(
        msg_id="m-tuner",
        task_id="task-t418-tuner",
        **{"from": "chief"},
        to="tuner",
        priority="normal",
        kind="task",
        created_at=now,
        deadline=now + timedelta(minutes=1),
        payload=payload,
    )


def test_tuner_propose_is_bounded_and_training_only():
    proposal = TunerWorker.propose(
        opaque_id="strat-abc123",
        params={"lookback": [5, 10], "threshold": [0.1, 0.2]},
        trials=4,
        train_range="2020-2023",
    )

    assert proposal["proposal_id"].startswith("tune-")
    assert proposal["trials"] == 4
    assert proposal["status"] == "proposed"
    assert proposal["multiple_testing_required"] is True
    assert proposal["holdout_access"] is False
    assert proposal["write_access"] is False
    assert proposal["broker_access"] is False


@pytest.mark.parametrize(
    "kwargs",
    [
        {"opaque_id": "", "params": {}},
        {"opaque_id": "strat-a", "params": {}, "trials": 0},
        {"opaque_id": "strat-a", "params": {}, "trials": 41},
        {"opaque_id": "strat-a", "params": {}, "train_range": "holdout-2024"},
    ],
)
def test_tuner_rejects_invalid_or_holdout_requests(kwargs):
    with pytest.raises(ValueError):
        TunerWorker.propose(**kwargs)


@pytest.mark.asyncio
async def test_tuner_worker_returns_idempotent_shadow_result():
    worker = TunerWorker()
    payload = {
        "candidate": {"opaque_id": "strat-abc123"},
        "params": {"lookback": [5, 10]},
        "trials": 2,
    }

    first = await worker.handle(message(payload))
    second = await worker.handle(message(payload))

    assert first == second
    assert first["proposal"]["train_range"] == "2020-2023"
    assert first["holdout_access"] is False
    assert first["write_access"] is False
    assert first["broker_access"] is False
