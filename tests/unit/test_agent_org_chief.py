from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.chief import ChiefPlanner


NOW = datetime(2026, 12, 31, 10, tzinfo=UTC)


def test_chief_plans_idempotent_worker_task() -> None:
    planner = ChiefPlanner()
    first = planner.plan(task_id="t1", worker="research", payload={"kind": "idea"}, now=NOW)
    second = planner.plan(task_id="t1", worker="research", now=NOW)
    assert first == second
    assert first.from_agent == "chief"
    assert first.to == "research"
    assert first.deadline == NOW + timedelta(minutes=10)
    assert len(planner.pending()) == 1


def test_chief_rejects_non_worker_targets_and_expired_deadlines() -> None:
    planner = ChiefPlanner()
    with pytest.raises(PermissionError):
        planner.plan(task_id="t1", worker="owner", now=NOW)
    with pytest.raises(ValueError):
        planner.plan(task_id="t2", worker="auditor", deadline=NOW, now=NOW)


def test_chief_is_bounded_and_completion_is_idempotent() -> None:
    planner = ChiefPlanner(max_pending=1)
    planner.plan(task_id="t1", worker="ops", now=NOW)
    with pytest.raises(MemoryError):
        planner.plan(task_id="t2", worker="ops", now=NOW)
    assert planner.complete("t1") is True
    assert planner.complete("t1") is False
