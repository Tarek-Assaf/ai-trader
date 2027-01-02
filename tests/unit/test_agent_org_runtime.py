from trader.agent_org.auditor import AuditorWorker
from trader.agent_org.runtime import build_shadow_organization, build_shadow_workers
from trader.agent_org.trade_manager_shadow import TradeManagerShadowWorker


def test_shadow_registry_wires_all_non_writing_workers():
    workers = build_shadow_workers(object())  # type: ignore[arg-type]

    assert set(workers) == {
        "market_data",
        "performance",
        "auditor",
        "collector",
        "data_steward",
        "ops",
        "research",
        "tuner",
        "trade_manager",
    }
    assert isinstance(workers["auditor"], AuditorWorker)
    assert isinstance(workers["trade_manager"], TradeManagerShadowWorker)
    assert "executor" not in workers
    assert all(not worker.tools.write for worker in workers.values())


def test_shadow_registry_instances_are_independent():
    first = build_shadow_workers(object())  # type: ignore[arg-type]
    second = build_shadow_workers(object())  # type: ignore[arg-type]

    assert first.keys() == second.keys()
    assert all(first[name] is not second[name] for name in first)


def test_shadow_organization_wires_chief_to_workers():
    organization = build_shadow_organization(object())  # type: ignore[arg-type]
    assert organization.chief.pending() == ()
    envelope = organization.chief.plan(
        task_id="t-chief",
        worker="research",
        payload={"hypothesis": "test"},
    )
    assert envelope.to == "research"
    assert set(organization.workers) == set(build_shadow_workers(object()))


def test_chief_can_route_to_every_registered_worker():
    organization = build_shadow_organization(object())  # type: ignore[arg-type]

    envelope = organization.chief.plan(
        task_id="t-market-data",
        worker="market_data",
        payload={"provider": "shadow", "operation": "market_data"},
    )

    assert envelope.to == "market_data"
