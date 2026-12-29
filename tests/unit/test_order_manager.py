"""Offline execution failure and recovery checks."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from sqlalchemy import create_engine

from trader.core.db import tables
from trader.execution.brokers.base import BatchOrderError, Direction, OrderRejected, OrderRequest
from trader.execution.brokers.capital_com import CapitalComBroker
from trader.execution.brokers.paper import PaperBroker, PaperExecutionCosts
from trader.execution.control import (
    CompositeControlSource,
    ControlMode,
    FlagFileControlSource,
    RedisControlSource,
)
from trader.execution.journal import ExecutionJournal
from trader.execution.manager import (
    BoundApproval,
    ExecutionPaused,
    LeaseLostBeforeRetry,
    OrderManager,
    bounded_leg_cycle_id,
)
from trader.risk.guardian import RiskDecision


class Lease:
    fail = False

    def acquire(self):
        self.check()

    def check(self):
        if self.fail:
            raise RuntimeError("lost")


class Broker(PaperBroker):
    calls = 0
    timeout = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.working_orders = []
        self.fail_close = False

    def place_order(self, order):
        self.calls += 1
        receipt = super().place_order(order)
        if self.timeout:
            raise TimeoutError("accepted but reply lost")
        return receipt

    def get_open_orders(self):
        return tuple(self.working_orders)

    def cancel_working_order(self, deal_id):
        self.working_orders = [
            order
            for order in self.working_orders
            if order.get("workingOrderData", {}).get("dealId") != deal_id
        ]
        if any(
            order.get("workingOrderData", {}).get("dealId") == deal_id
            for order in self.working_orders
        ):
            raise ValueError("working order could not be canceled")
        return f"paper-cancel-{deal_id}"

    def close_position(self, deal_id):
        if self.fail_close:
            self.fail_close = False
            raise OSError("temporary close failure")
        return super().close_position(deal_id)


def setup(
    tmp_path, *, pnl=None, approve=None, control_source=None, control_writer=None, manage=None
):
    engine = create_engine(f"sqlite:///{tmp_path / 'execution.db'}")
    tables["trade_intents"].create(engine)
    tables["snapshots"].create(engine)
    journal = ExecutionJournal(engine)
    broker = Broker(
        starting_cash=Decimal("1000"),
        currency="USD",
        costs=PaperExecutionCosts(
            spread_points={"US100": Decimal("2")},
            slippage_points={"US100": Decimal("0.5")},
        ),
    )
    alerts = []
    lease = Lease()

    def approval(order, cycle):
        return BoundApproval(order, cycle, RiskDecision(True, order.size, (), ()))

    if control_writer is None:
        control_writer = RedisControlSource(Redis())
    if control_source is None:
        control_source = CompositeControlSource(
            (FlagFileControlSource(tmp_path / "control"), control_writer)
        )

    manager = OrderManager(
        broker,
        journal,
        lease,
        Lease(),
        approve or approval,
        pnl or (lambda positions: None),
        alerts.append,
        control_source,
        control_writer,
        manage or (lambda positions: None),
    )
    manager.startup()
    order = OrderRequest(
        "cycle-1", "US100", Direction.BUY, Decimal("1"), Decimal("100"), Decimal("90")
    )
    return manager, broker, journal, lease, alerts, order


class Redis:
    def __init__(self):
        self.values = {}
        self.fail = False

    def get(self, key):
        if self.fail:
            raise OSError("unavailable")
        return self.values.get(key)

    def set(self, key, value):
        if self.fail:
            raise OSError("unavailable")
        self.values[key] = value

    def delete(self, key):
        if self.fail:
            raise OSError("unavailable")
        self.values.pop(key, None)


def test_duplicate_trigger_never_submits_twice(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    assert manager.submit("cycle-1", order)
    assert manager.submit("cycle-1", order) is None
    assert broker.calls == 1
    assert journal.get("cycle-1")["initial_stop"] == "90"


def test_submit_timing_log_contains_each_execution_stage(tmp_path, caplog):
    manager, _broker, _journal, _lease, _alerts, order = setup(tmp_path)
    caplog.set_level("INFO", logger="trader.execution.manager")

    assert manager.submit("cycle-1", order) is not None

    timing = next(
        record.message for record in caplog.records if "order submit timing" in record.message
    )
    for stage in (
        "reconcile_ms=",
        "guardian_ms=",
        "reservation_ms=",
        "broker_ms=",
        "receipt_validation_ms=",
        "journal_ms=",
        "verification_schedule_ms=",
        "total_ms=",
        "alert_to_entry_ms=na",
    ):
        assert stage in timing


def test_concurrent_duplicate_triggers_submit_once(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    manager, broker, _, _, _, order = setup(tmp_path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: manager.submit("cycle-1", order), range(20)))
    assert sum(result is not None for result in results) == 1
    assert broker.calls == 1


def test_capital_style_parallel_reconcile_reads_overlap(tmp_path):
    class ParallelBroker(Broker):
        parallel_read_safe = True

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.barrier = None

        def get_positions(self):
            if self.barrier is not None:
                self.barrier.wait(timeout=2)
            return super().get_positions()

        def get_open_orders(self):
            if self.barrier is not None:
                self.barrier.wait(timeout=2)
            return super().get_open_orders()

    engine = create_engine(f"sqlite:///{tmp_path / 'execution.db'}")
    tables["trade_intents"].create(engine)
    tables["snapshots"].create(engine)
    journal = ExecutionJournal(engine)
    broker = ParallelBroker(starting_cash=Decimal("1000"), currency="USD")
    lease = Lease()
    manager = OrderManager(
        broker,
        journal,
        lease,
        Lease(),
        lambda order, cycle: BoundApproval(order, cycle, RiskDecision(True, order.size, (), ())),
        lambda positions: None,
        lambda message: None,
        CompositeControlSource(
            (FlagFileControlSource(tmp_path / "control"), RedisControlSource(Redis()))
        ),
        RedisControlSource(Redis()),
        lambda positions: None,
    )
    manager.startup()
    broker.barrier = Barrier(2)
    assert manager.reconcile()


def test_runtime_order_calls_only_exist_in_manager():
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "src" / "trader"
    callers = []
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "place_order":
                    callers.append(path.relative_to(root).as_posix())
    assert callers == ["execution/manager.py"]


def test_redis_loss_before_order_fails_closed(tmp_path):
    manager, broker, _, lease, alerts, order = setup(tmp_path)
    lease.fail = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert broker.calls == 0 and manager.paused and alerts


def test_timeout_after_acceptance_polls_and_does_not_retry(tmp_path):
    manager, broker, journal, _, alerts, order = setup(tmp_path)
    broker.timeout = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert len(manager.positions) == 1
    assert journal.get("cycle-1")["execution_state"] == "ambiguous"
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert broker.calls == 1 and alerts


def test_exact_broker_position_recovers_ambiguous_intent_without_resubmission(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    broker.auto_recover_exact_unresolved = True
    broker.timeout = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    deal = broker.get_positions()[0].deal_id

    assert manager.reconcile()
    assert not manager.paused
    recovered = journal.get("cycle-1")
    assert recovered is not None
    assert recovered["execution_state"] == "submitted"
    assert recovered["deal_id"] == deal
    assert broker.calls == 1


def test_stale_flat_ambiguous_intent_auto_resolves_as_rejected(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve(order.client_order_id, order)
    journal.mark(order.client_order_id, "ambiguous")
    payload = journal.get(order.client_order_id)
    assert payload is not None
    payload["reserved_at"] = (datetime.now(UTC) - timedelta(minutes=16)).isoformat()
    with manager._journal._engine.begin() as connection:
        connection.execute(
            tables["trade_intents"]
            .update()
            .where(tables["trade_intents"].c.id == order.client_order_id)
            .values(payload=payload)
        )

    assert manager.reconcile()
    assert not manager.paused
    assert journal.get(order.client_order_id)["execution_state"] == "rejected"
    assert "auto:" in journal.get(order.client_order_id)["operator_resolutions"][-1]["reason"]


def test_stale_ambiguous_intent_auto_resolves_closed_activity(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve(order.client_order_id, order)
    journal.mark(order.client_order_id, "ambiguous")
    payload = journal.get(order.client_order_id)
    assert payload is not None
    reserved_at = datetime.now(UTC) - timedelta(minutes=16)
    payload["reserved_at"] = reserved_at.isoformat()
    with manager._journal._engine.begin() as connection:
        connection.execute(
            tables["trade_intents"]
            .update()
            .where(tables["trade_intents"].c.id == order.client_order_id)
            .values(payload=payload)
        )
    broker.get_activity = lambda start, end: (
        {
            "type": "POSITION",
            "status": "EXECUTED",
            "action": "OPENED",
            "epic": order.epic,
            "direction": order.direction.value,
            "size": str(order.size),
            "timestamp": reserved_at.isoformat(),
        },
        {
            "type": "POSITION",
            "status": "CLOSED",
            "action": "CLOSED",
            "epic": order.epic,
            "direction": order.direction.value,
            "size": str(order.size),
            "timestamp": (reserved_at + timedelta(minutes=1)).isoformat(),
        },
    )

    assert manager.reconcile()
    assert not manager.paused
    assert journal.get(order.client_order_id)["execution_state"] == "closed"


def test_recent_or_partially_attributed_ambiguous_intent_stays_paused(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve(order.client_order_id, order)
    journal.mark(order.client_order_id, "ambiguous")
    reserved_at = datetime.now(UTC) - timedelta(minutes=16)
    payload = journal.get(order.client_order_id)
    assert payload is not None
    payload["reserved_at"] = reserved_at.isoformat()
    with manager._journal._engine.begin() as connection:
        connection.execute(
            tables["trade_intents"]
            .update()
            .where(tables["trade_intents"].c.id == order.client_order_id)
            .values(payload=payload)
        )
    broker.get_activity = lambda start, end: (
        {
            "type": "ORDER",
            "status": "ACCEPTED",
            "action": "OPENED",
            "epic": order.epic,
            "direction": order.direction.value,
            "size": str(order.size),
            "timestamp": reserved_at.isoformat(),
        },
    )

    assert not manager.reconcile()
    assert manager.paused
    assert journal.get(order.client_order_id)["execution_state"] == "ambiguous"


def test_approval_for_changed_order_is_rejected(tmp_path):
    def wrong(order, cycle):
        return BoundApproval(
            replace(order, size=Decimal("2")), cycle, RiskDecision(True, order.size, (), ())
        )

    manager, broker, _, _, _, order = setup(tmp_path, approve=wrong)
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert broker.calls == 0


def test_pnl_exception_pauses_and_alerts(tmp_path):
    manager, broker, _, _, alerts, order = setup(tmp_path)

    def failure(positions):
        raise ValueError("non-positive equity")

    manager._check_pnl = failure
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert manager.paused and alerts and broker.calls == 0


def test_pause_is_durable_and_requires_explicit_recovery(tmp_path):
    manager, broker, journal, lease, alerts, order = setup(tmp_path)
    lease.fail = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    lease.fail = False
    assert journal.is_paused()
    manager.startup()
    assert manager.paused
    manager.resume()
    assert not manager.paused and not journal.is_paused()


def test_process_killed_after_reservation_never_resubmits(tmp_path):
    import subprocess
    import sys

    manager, broker, journal, lease, alerts, order = setup(tmp_path)
    script = tmp_path / "reserve.txt"
    database_url = "sqlite:///" + str(tmp_path / "execution.db")
    script.write_text(
        "from sqlalchemy import create_engine\n"
        "from trader.execution.journal import ExecutionJournal\n"
        "from trader.execution.brokers.base import OrderRequest, Direction\n"
        "from decimal import Decimal\n"
        "import time\n"
        f"j = ExecutionJournal(create_engine({database_url!r}))\n"
        "j.reserve('cycle-1', OrderRequest('cycle-1','US100',Direction.BUY,"
        "Decimal('1'),Decimal('100'),Decimal('90')))\n"
        "print('reserved', flush=True)\n"
        "time.sleep(60)\n"
    )
    process = subprocess.Popen([sys.executable, str(script)], stdout=subprocess.PIPE, text=True)
    try:
        assert process.stdout.readline().strip() == "reserved"
        process.terminate()
        process.wait(timeout=10)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
    assert not journal.reserve("cycle-1", order)
    manager.startup()
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert broker.calls == 0 and manager.paused and alerts
    manager.resolve_intent("cycle-1", "rejected", reason="operator verified empty broker state")
    manager.resume()
    assert manager.submit("cycle-1", order) is None
    assert broker.calls == 0


def test_rejected_resolution_chunks_activity_older_than_one_day(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve("cycle-1", order)
    journal.mark("cycle-1", "ambiguous")
    assert manager.reconcile() is False
    assert manager.paused

    payload = journal.get("cycle-1")
    assert payload is not None
    payload["reserved_at"] = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    with manager._journal._engine.begin() as connection:
        connection.execute(
            tables["trade_intents"]
            .update()
            .where(tables["trade_intents"].c.id == "cycle-1")
            .values(payload=payload)
        )

    windows: list[timedelta] = []
    original_get_activity = broker.get_activity

    def bounded_get_activity(start, end):
        windows.append(end - start)
        return original_get_activity(start, end)

    broker.get_activity = bounded_get_activity
    manager.resolve_intent("cycle-1", "rejected", reason="owner verified no broker activity")
    assert len(windows) >= 3
    assert max(windows) <= timedelta(hours=23)


def test_owner_resume_resolves_flat_orphaned_intent_without_retry(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve(order.client_order_id, order)
    journal.mark(order.client_order_id, "ambiguous")
    manager._pause("broker_state_mismatch")

    manager.resume()

    assert not manager.paused
    assert not journal.is_paused()
    assert journal.get(order.client_order_id)["execution_state"] == "rejected"
    assert broker.calls == 0


def test_owner_resume_keeps_pause_for_cycle_matching_activity(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    journal.reserve(order.client_order_id, order)
    journal.mark(order.client_order_id, "ambiguous")
    manager._pause("broker_state_mismatch")
    reserved_at = datetime.fromisoformat(journal.get(order.client_order_id)["reserved_at"])
    broker.get_activity = lambda start, end: (
        {
            "epic": order.epic,
            "direction": order.direction.value,
            "size": str(order.size),
            "timestamp": reserved_at.isoformat(),
        },
    )

    with pytest.raises(ExecutionPaused, match="resume blocked: broker_state_mismatch"):
        manager.resume()

    assert manager.paused
    assert journal.get(order.client_order_id)["execution_state"] == "ambiguous"


def test_accepted_timeout_can_be_matched_and_resumed_without_resubmission(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    broker.timeout = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    deal = broker.get_positions()[0].deal_id
    with pytest.raises(ExecutionPaused):
        manager.resolve_intent("cycle-1", "rejected", reason="not actually rejected")
    manager.resolve_intent("cycle-1", "matched", deal_id=deal, reason="broker position verified")
    assert journal.get("cycle-1")["operator_resolutions"]
    manager.resume()
    assert manager.submit("cycle-1", order) is None
    assert broker.calls == 1


def test_accepted_and_broker_closed_intent_can_be_resolved_without_resubmission(tmp_path):
    manager, broker, journal, _, _, order = setup(tmp_path)
    broker.timeout = True
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    deal = broker.get_positions()[0].deal_id
    broker.close_position(deal)
    manager.resolve_intent(
        "cycle-1",
        "closed",
        reason="broker activity proved acceptance and closure",
    )
    manager.resume()
    assert journal.get("cycle-1")["execution_state"] == "closed"
    assert manager.submit("cycle-1", order) is None
    assert broker.calls == 1


def test_closed_resolution_requires_distinct_acceptance_and_close_evidence(tmp_path):
    manager, _, _, _, _, order = setup(tmp_path)
    assert not manager._activity_confirms_closed(
        order, [{"type": "POSITION", "status": "EXECUTED", "action": "OPENED", "epic": "US100"}]
    )
    assert manager._activity_confirms_closed(
        order,
        [
            {"type": "POSITION", "status": "EXECUTED", "action": "OPENED", "epic": "US100"},
            {"type": "POSITION", "status": "ACCEPTED", "source": "SL", "epic": "US100"},
        ],
    )


def test_normal_exit_and_partial_close_allow_next_cycle(tmp_path):
    manager, broker, _, _, _, order = setup(tmp_path)
    receipt = manager.submit("cycle-1", order)
    broker.close_partial(receipt.deal_id, Decimal("0.5"))
    assert manager.reconcile() and not manager.paused
    # A real quote update triggers PaperBroker's server-side bracket handling.
    closed = broker.update_quote("US100", bid=Decimal("85"), ask=Decimal("87"))
    assert receipt.deal_id in closed
    assert manager.reconcile() and not manager.paused
    broker.update_quote("US100", bid=Decimal("99"), ask=Decimal("101"))
    assert manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))


@pytest.mark.parametrize("mismatch", ["larger", "unknown"])
def test_larger_or_unknown_broker_position_pauses(tmp_path, mismatch):
    manager, broker, _, _, alerts, order = setup(tmp_path)
    receipt = manager.submit("cycle-1", order)
    if mismatch == "larger":
        broker._positions[receipt.deal_id] = replace(receipt.position, size=Decimal("2"))
    else:
        broker.place_order(replace(order, client_order_id="external"))
    assert not manager.reconcile()
    assert manager.paused and alerts


def test_tick_renews_both_leases_and_lost_guardian_pauses(tmp_path):
    manager, _, _, _, alerts, _ = setup(tmp_path)

    class ExpiringLease:
        checks = 0
        fail = False

        def check(self):
            self.checks += 1
            if self.fail:
                raise RuntimeError("expired")

    guardian = ExpiringLease()
    manager._guardian_lease = guardian
    manager._last_reconcile = None
    manager.tick()
    assert guardian.checks == 1
    guardian.fail = True
    manager._last_reconcile = None
    with pytest.raises(ExecutionPaused):
        manager.tick()
    assert manager.paused and alerts


def test_pause_keeps_managing_existing_positions_and_rejects_new_entries(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    managed = []
    manager, broker, _, _, _, order = setup(
        tmp_path, control_source=source, control_writer=writer, manage=managed.append
    )
    manager.submit("cycle-1", order)
    position = broker.get_positions()[0]
    writer.set(ControlMode.PAUSE)
    manager.tick()
    assert broker.get_positions() == (position,)
    assert managed[-1] == (position,)
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))
    writer.set(ControlMode.RESUME)
    manager.tick()
    assert not manager.paused


def test_startup_pause_reconciles_positions_before_management(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _, alerts, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    manager.submit("cycle-1", order)
    position = broker.get_positions()[0]
    writer.set(ControlMode.PAUSE)
    managed = []

    def approval(request, cycle):
        return BoundApproval(request, cycle, RiskDecision(True, request.size, (), ()))

    restarted = OrderManager(
        broker,
        journal,
        Lease(),
        Lease(),
        approval,
        lambda positions: None,
        alerts.append,
        source,
        writer,
        managed.append,
    )
    restarted.startup()
    assert restarted.paused
    assert restarted.positions == (position,)
    restarted.tick()
    assert managed == [(position,)]


def test_kill_flattens_and_survives_restart_until_explicit_resume(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _, _, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    manager.submit("cycle-1", order)
    writer.set(ControlMode.KILL)
    manager.tick()
    assert broker.get_positions() == ()
    assert manager.paused and journal.is_killed()

    def approval(request, cycle):
        return BoundApproval(request, cycle, RiskDecision(True, request.size, (), ()))

    restarted = OrderManager(
        broker,
        journal,
        Lease(),
        Lease(),
        approval,
        lambda positions: None,
        lambda reason: None,
        source,
        writer,
        lambda positions: None,
    )
    restarted.startup()
    next_order = replace(order, client_order_id="cycle-2")
    assert restarted.paused
    with pytest.raises(ExecutionPaused):
        restarted.submit("cycle-2", replace(next_order, client_order_id="cycle-2"))
    writer.set(ControlMode.RESUME)
    restarted.tick()
    assert not restarted.paused and not journal.is_killed()
    assert restarted.submit("cycle-2", replace(next_order, client_order_id="cycle-2"))


def test_kill_during_order_closes_new_fill_before_returning(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _, _, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    original_place = broker.place_order

    def kill_after_accept(request):
        receipt = original_place(request)
        writer.set(ControlMode.KILL)
        return receipt

    broker.place_order = kill_after_accept
    with pytest.raises(ExecutionPaused, match="kill activated during order submission"):
        manager.submit("cycle-1", order)
    assert broker.calls == 1
    assert broker.get_positions() == ()
    assert journal.is_killed()


def test_kill_latched_when_ambiguous_single_order_flattens_recovered_fill(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _lease, _alerts, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    original_place = broker.place_order

    def accepted_then_lost(request):
        original_place(request)
        writer.set(ControlMode.KILL)
        raise TimeoutError("reply lost after acceptance")

    broker.place_order = accepted_then_lost
    with pytest.raises(ExecutionPaused, match="order outcome requires reconciliation"):
        manager.submit(
            "cycle-ambiguous-kill", replace(order, client_order_id="cycle-ambiguous-kill")
        )

    assert broker.get_positions() == ()
    assert journal.is_killed()


def test_kill_latched_when_ambiguous_staged_leg_flattens_recovered_fill(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _lease, _alerts, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    manager._staged_leg_submission = True
    original_place = broker.place_order

    def accepted_then_lost(request):
        original_place(request)
        writer.set(ControlMode.KILL)
        raise TimeoutError("reply lost after acceptance")

    broker.place_order_batch = accepted_then_lost
    cycle_id = "tai-tv-staged-kill-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    with pytest.raises(ExecutionPaused, match="order outcome requires reconciliation"):
        manager.submit_batch(cycle_id, orders)

    assert broker.get_positions() == ()
    assert journal.is_killed()


def test_kill_is_checked_after_approval_and_before_order_call(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))

    def approval(request, cycle):
        writer.set(ControlMode.KILL)
        return BoundApproval(request, cycle, RiskDecision(True, request.size, (), ()))

    manager, broker, journal, _, _, order = setup(
        tmp_path, approve=approval, control_source=source, control_writer=writer
    )
    with pytest.raises(ExecutionPaused, match="control activated before broker submission"):
        manager.submit("cycle-1", order)
    assert broker.calls == 0 and journal.is_killed()
    assert journal.get("cycle-1")["execution_state"] == "rejected"


def test_kill_cancels_working_orders_and_retries_failed_flatten(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _, alerts, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    manager.submit("cycle-1", order)
    broker.working_orders.append({"workingOrderData": {"dealId": "working-1"}})
    broker.fail_close = True
    writer.set(ControlMode.KILL)
    manager.tick()
    assert broker.get_positions() and broker.get_open_orders() == ()
    assert manager.paused and journal.is_killed() and alerts
    manager.tick()
    assert broker.get_positions() == () and broker.get_open_orders() == ()


def test_volume_flag_is_independent_and_kill_precedes_pause(tmp_path):
    flags = tmp_path / "control"
    flags.mkdir()
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(flags), writer))
    (flags / "pause.flag").touch()
    assert source.read() is ControlMode.PAUSE
    (flags / "kill.flag").touch()
    assert source.read() is ControlMode.KILL


def test_control_source_failure_fails_closed(tmp_path):
    redis = Redis()
    redis.fail = True
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, _, _, alerts, order = setup(tmp_path, control_source=source)
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", order)
    assert broker.calls == 0 and manager.paused and alerts


def test_resume_resets_external_alert_latches_for_second_pause(tmp_path):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, _, _, _, alerts, _ = setup(tmp_path, control_source=source, control_writer=writer)
    writer.set(ControlMode.PAUSE)
    manager.tick()
    assert alerts.count("external_pause") == 1
    writer.set(ControlMode.RESUME)
    manager.tick()
    assert not manager.paused
    writer.set(ControlMode.PAUSE)
    manager.tick()
    assert alerts.count("external_pause") == 2


class PreviousOwnerLease(Lease):
    """A lease still held by the previous process for a few more attempts."""

    def __init__(self, failures: int) -> None:
        self.failures = failures

    def acquire(self):
        if self.failures > 0:
            self.failures -= 1
            raise RuntimeError("held by the previous process")


def test_startup_waits_for_a_lease_the_previous_process_still_holds(tmp_path):
    manager, _, _, _, alerts, _ = setup(tmp_path)
    manager._started = False
    manager._paused = True
    manager._execution_lease = PreviousOwnerLease(1)
    manager._startup_lease_wait = 5.0
    manager.startup()
    assert manager._started and not manager.paused
    assert "execution_startup_failed" not in alerts


def test_startup_without_wait_pauses_when_the_lease_is_held(tmp_path):
    manager, _, _, _, alerts, _ = setup(tmp_path)
    manager._started = False
    manager._execution_lease = PreviousOwnerLease(1)
    with pytest.raises(ExecutionPaused):
        manager.startup()
    assert manager.paused and "execution_startup_failed" in alerts


def test_shutdown_releases_both_leases_and_refuses_entries(tmp_path):
    manager, _, _, _, _, order = setup(tmp_path)
    released = []

    class ReleasingLease(Lease):
        def release(self):
            released.append(True)

    manager._execution_lease = ReleasingLease()
    manager._guardian_lease = ReleasingLease()
    manager.shutdown()
    assert len(released) == 2 and manager.paused
    with pytest.raises(ExecutionPaused, match="not started"):
        manager.submit("cycle-after-shutdown", order)


def test_persistent_pause_reason_alerts_once_until_resume(tmp_path):
    manager, _, _, _, alerts, _ = setup(tmp_path)
    manager._pause("execution_lease_lost")
    manager._pause("execution_lease_lost")
    assert alerts.count("execution_lease_lost") == 1
    manager._pause("broker_state_mismatch")
    assert alerts.count("broker_state_mismatch") == 1


def _tai_runner(manager, broker, alerts):
    from trader.experiments.tai_demo import (
        TaiDemoRunner,
        TaiDemoSettings,
        TaiSignal,
    )

    signal = TaiSignal(Direction.BUY, Decimal("100"), Decimal("90"))
    return TaiDemoRunner(
        settings=TaiDemoSettings("demo", "paper", False, True),
        order_manager=manager,
        position_gateway=broker,
        signal_provider=lambda _bar: signal,
        order_factory=lambda sig, cycle_id: OrderRequest(
            cycle_id,
            "US100",
            sig.direction,
            Decimal("1"),
            sig.entry,
            sig.stop,
            sig.levels()[2],
        ),
        control=type("C", (), {"read": lambda self: ControlMode.RUN})(),
        alert=alerts.append,
    )


def _tai_bar():
    from datetime import UTC, datetime

    from trader.experiments.tai_demo import ClosedBar

    return ClosedBar(
        datetime(2026, 10, 19, 8, 0, tzinfo=UTC),
        "US100",
        Decimal("100"),
        Decimal("100"),
        Decimal("100"),
        Decimal("100"),
        closed=True,
        market_open=True,
        in_break=False,
    )


def test_tai_signal_reaches_the_broker_through_the_real_order_manager(tmp_path):
    manager, broker, _journal, _lease, alerts, _order = setup(tmp_path)
    runner = _tai_runner(manager, broker, alerts)
    outcome = runner.on_bar(_tai_bar())
    assert outcome.action == "SUBMITTED"
    assert broker.calls == 1
    assert len(broker.get_positions()) == 1
    manager.tick()
    assert not manager.paused
    assert runner.on_bar(_tai_bar()).reason == "one_position_rule"
    assert broker.calls == 1


def test_tai_signal_is_refused_when_the_manager_is_not_started(tmp_path):
    manager, broker, _journal, _lease, alerts, _order = setup(tmp_path)
    manager.shutdown()
    outcome = _tai_runner(manager, broker, alerts).on_bar(_tai_bar())
    assert outcome.action != "SUBMITTED"
    assert broker.calls == 0


def test_unresolved_order_pauses_as_mismatch_even_when_the_broker_limits_activity_to_a_day(
    tmp_path,
):
    from datetime import timedelta

    manager, broker, journal, _lease, alerts, order = setup(tmp_path)

    def strict_activity(start, end):
        if end - start > timedelta(days=1):
            raise ValueError("activity interval must be positive and at most one day")
        return ()

    broker.get_activity = strict_activity
    journal.reserve("cycle-1", order)
    journal.mark("cycle-1", "ambiguous")

    assert manager.reconcile() is False
    assert manager.paused
    assert alerts[-1] == "broker_state_mismatch"


def test_a_broker_refusal_is_recorded_without_pausing_the_bot(tmp_path):
    from trader.execution.brokers.base import OrderRejected

    manager, broker, journal, _lease, alerts, order = setup(tmp_path)

    def refuse(_order):
        raise OrderRejected("error.invalid.stoploss.minvalue")

    broker.place_order = refuse

    with pytest.raises(ExecutionPaused, match="error.invalid.stoploss.minvalue"):
        manager.submit("cycle-1", order)

    assert journal.get("cycle-1")["execution_state"] == "rejected"
    assert not manager.paused
    assert alerts[-1] == "order_rejected_by_broker"


def test_definite_three_leg_refusal_surfaces_stop_limit_without_latching(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    cycle_id = "tai-tv-20261216T011805-US100-retry"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )

    def refuse_all(candidates):
        raise BatchOrderError(
            "three-leg batch has definitely refused leg(s) after one retry",
            failed_orders=candidates,
            ambiguous=False,
            refusal_reason=("the broker refused the order: error.invalid.stoploss.maxvalue: 87.6"),
        )

    broker.place_orders_batch = refuse_all

    with pytest.raises(ExecutionPaused, match="error.invalid.stoploss.maxvalue: 87.6"):
        manager.submit_batch(cycle_id, orders)

    assert all(
        journal.get(order.client_order_id)["execution_state"] == "rejected" for order in orders
    )
    assert not manager.paused


def test_batch_kill_during_blocked_retry_flattens_and_does_not_report_entry(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    cycle_id = "tai-tv-kill-before-retry-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )

    def blocked_batch(candidates):
        receipts = (broker.place_order(candidates[0]), broker.place_order(candidates[2]))
        journal.save_kill("test_kill_before_retry")
        raise BatchOrderError(
            "three-leg batch has definitely refused leg(s) after one retry",
            receipts=receipts,
            failed_orders=(candidates[1],),
            rejected_orders=(candidates[1],),
            rejected_errors=(ExecutionPaused("control activated before broker retry"),),
            ambiguous=False,
            refusal_reason="retry blocked by kill",
        )

    broker.batch_submission_enabled = True
    broker.place_orders_batch = blocked_batch
    with pytest.raises(ExecutionPaused, match="kill activated"):
        manager.submit_batch(cycle_id, orders)

    assert journal.is_killed()
    assert broker.get_positions() == ()
    assert all(
        journal.get(candidate.client_order_id)["execution_state"] != "reserved"
        for candidate in orders
    )


def test_batch_retry_lease_loss_has_explicit_pause_reason(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    cycle_id = "tai-tv-lease-before-retry-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )
    rejected = orders[1]

    def lease_lost_batch(candidates):
        receipts = (broker.place_order(candidates[0]), broker.place_order(candidates[2]))
        raise BatchOrderError(
            "three-leg batch has definitely refused leg(s) after one retry",
            receipts=receipts,
            failed_orders=(rejected,),
            rejected_orders=(rejected,),
            rejected_errors=(LeaseLostBeforeRetry("execution"),),
            ambiguous=False,
            refusal_reason="execution lease lost before retry",
        )

    broker.batch_submission_enabled = True
    broker.place_orders_batch = lease_lost_batch
    with pytest.raises(ExecutionPaused, match="execution_lease_lost"):
        manager.submit_batch(cycle_id, orders)

    assert journal.pause_reason() == "execution_lease_lost"
    assert all(
        journal.get(candidate.client_order_id)["execution_state"] != "reserved"
        for candidate in orders
    )


@pytest.mark.parametrize(
    ("lease_attr", "pause_reason"),
    (("_execution_lease", "execution_lease_lost"), ("_guardian_lease", "guardian_lease_lost")),
)
def test_real_capital_batch_retry_lease_loss_pauses_and_clears_reserved_rows(
    tmp_path, lease_attr, pause_reason
):
    from test_capital_com_broker import FakeCapitalClient

    manager, paper, journal, _lease, _alerts, order = setup(tmp_path)
    capital = CapitalComBroker(FakeCapitalClient(), enable_demo_orders=True)
    cycle_id = "tai-tv-real-lease-before-retry-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )
    lease = getattr(manager, lease_attr)
    original = paper.place_order

    def stub_leg(candidate):
        if candidate.client_order_id == orders[1].client_order_id:
            lease.fail = True
            raise OrderRejected("temporary_refusal")
        if candidate.client_order_id.endswith("-retry1"):
            raise AssertionError("lease guard must block before a retry request")
        return original(candidate)

    capital.place_order_batch = stub_leg
    manager._broker = capital
    manager._entry_reconcile_required = False
    manager._has_submitted_entry = True
    manager._activity_since_reconcile = False
    manager._last_reconcile = datetime.now(UTC)

    with pytest.raises(ExecutionPaused, match="lease_lost"):
        manager.submit_batch(cycle_id, orders)

    assert journal.pause_reason() == pause_reason
    assert all(
        journal.get(candidate.client_order_id)["execution_state"] != "reserved"
        for candidate in orders
    )


@pytest.mark.parametrize(
    ("lease_attr", "pause_reason"),
    (("_execution_lease", "execution_lease_lost"), ("_guardian_lease", "guardian_lease_lost")),
)
def test_real_capital_batch_mixed_lease_loss_skips_reconcile(tmp_path, lease_attr, pause_reason):
    from test_capital_com_broker import FakeCapitalClient

    manager, paper, journal, _lease, _alerts, order = setup(tmp_path)
    capital = CapitalComBroker(FakeCapitalClient(), enable_demo_orders=True)
    cycle_id = "tai-tv-real-mixed-lease-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )
    lease = getattr(manager, lease_attr)
    original = paper.place_order

    def stub_leg(candidate):
        if candidate.client_order_id == orders[1].client_order_id:
            lease.fail = True
            raise OrderRejected("temporary_refusal")
        if candidate.client_order_id == orders[2].client_order_id:
            raise RuntimeError("lost reply")
        return original(candidate)

    capital.place_order_batch = stub_leg
    manager._broker = capital
    manager._entry_reconcile_required = False
    manager._has_submitted_entry = True
    manager._activity_since_reconcile = False
    manager._last_reconcile = datetime.now(UTC)

    with pytest.raises(ExecutionPaused, match="lease_lost"):
        manager.submit_batch(cycle_id, orders)

    assert journal.pause_reason() == pause_reason
    assert all(
        journal.get(candidate.client_order_id)["execution_state"] != "reserved"
        for candidate in orders
    )


@pytest.mark.parametrize(
    ("lease_attr", "pause_reason"),
    (("_execution_lease", "execution_lease_lost"), ("_guardian_lease", "guardian_lease_lost")),
)
def test_real_capital_batch_all_refused_lease_loss_pauses_before_empty_receipts(
    tmp_path, lease_attr, pause_reason
):
    from test_capital_com_broker import FakeCapitalClient

    manager, paper, journal, _lease, _alerts, order = setup(tmp_path)
    capital = CapitalComBroker(FakeCapitalClient(), enable_demo_orders=True)
    cycle_id = "tai-tv-real-all-refused-lease-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )
    lease = getattr(manager, lease_attr)

    def stub_leg(_candidate):
        lease.fail = True
        raise OrderRejected("temporary_refusal")

    capital.place_order_batch = stub_leg
    manager._broker = capital
    manager._entry_reconcile_required = False
    manager._has_submitted_entry = True
    manager._activity_since_reconcile = False
    manager._last_reconcile = datetime.now(UTC)

    with pytest.raises(ExecutionPaused, match="lease_lost"):
        manager.submit_batch(cycle_id, orders)

    assert journal.pause_reason() == pause_reason
    assert all(
        journal.get(candidate.client_order_id)["execution_state"] != "reserved"
        for candidate in orders
    )


def test_batch_mixed_outcomes_classify_every_real_leg_row(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    cycle_id = "tai-tv-mixed-outcome-US100"
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index in range(1, 4)
    )

    def mixed_batch(candidates):
        receipts = (broker.place_order(candidates[0]),)
        raise BatchOrderError(
            "three-leg batch has refused and/or ambiguous leg(s) after one retry",
            receipts=receipts,
            failed_orders=(orders[1], orders[2]),
            rejected_orders=(orders[1],),
            ambiguous_orders=(orders[2],),
            rejected_errors=(OrderRejected("invalid stop"),),
            ambiguous=True,
        )

    broker.batch_submission_enabled = True
    broker.place_orders_batch = mixed_batch
    with pytest.raises(ExecutionPaused, match="requires reconciliation"):
        manager.submit_batch(cycle_id, orders)

    assert journal.get(orders[0].client_order_id)["execution_state"] == "submitted"
    assert journal.get(orders[1].client_order_id)["execution_state"] == "rejected"
    assert journal.get(orders[2].client_order_id)["execution_state"] == "ambiguous"


def test_staged_three_leg_submission_sends_leg_one_before_parallel_siblings(tmp_path):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    calls: list[str] = []
    original = broker.place_order

    def place(candidate):
        calls.append(candidate.client_order_id)
        return original(candidate)

    broker.place_order_batch = place
    cycle_id = "tai-tv-staged-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    receipts = manager.submit_batch(cycle_id, orders)

    assert all(receipts)
    assert calls[0] == orders[0].client_order_id
    assert set(calls[1:]) == {orders[1].client_order_id, orders[2].client_order_id}


def _candidate1_orders(order, cycle_id: str):
    return tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )


def _seed_candidate1_rows(journal, orders, states, *, deal_id="deal-duplicate"):
    for candidate, state in zip(orders, states, strict=True):
        assert journal.reserve(candidate.client_order_id, candidate)
        journal.mark(
            candidate.client_order_id, state, deal_id=deal_id if state == "submitted" else None
        )


@pytest.mark.xfail(
    strict=True,
    reason="candidate 1 not implemented: no pause from sibling journal state",
)
def test_candidate1_duplicate_deal_reference_blocks_next_entry_until_reconcile(tmp_path):
    manager, _broker, journal, _lease, _alerts, order = setup(tmp_path)
    orders = _candidate1_orders(order, "tai-tv-candidate1-duplicate-US100")
    _seed_candidate1_rows(journal, orders, ("submitted", "submitted", "submitted"))
    manager.reconcile()

    with pytest.raises(ExecutionPaused, match="order_outcome_ambiguous"):
        manager.submit("candidate1-next", replace(order, client_order_id="candidate1-next"))

    assert all(
        journal.get(candidate.client_order_id)["execution_state"] == "submitted"
        for candidate in orders
    )
    assert journal.get("candidate1-next") is None


@pytest.mark.xfail(
    strict=True,
    reason="candidate 1 not implemented: no pause from sibling journal state",
)
def test_candidate1_orphan_leg_after_sibling_failure_blocks_next_entry(tmp_path):
    manager, _broker, journal, _lease, _alerts, order = setup(tmp_path)
    orders = _candidate1_orders(order, "tai-tv-candidate1-orphan-US100")
    _seed_candidate1_rows(
        journal, orders, ("submitted", "rejected", "ambiguous"), deal_id="deal-leg-1"
    )
    manager.reconcile()

    with pytest.raises(ExecutionPaused, match="order_outcome_ambiguous"):
        manager.submit("candidate1-next", replace(order, client_order_id="candidate1-next"))

    assert [journal.get(candidate.client_order_id)["execution_state"] for candidate in orders] == [
        "submitted",
        "rejected",
        "ambiguous",
    ]
    assert journal.get("candidate1-next") is None


@pytest.mark.xfail(strict=True, reason="candidate 1 not implemented")
def test_candidate1_partial_fill_records_filled_and_unfilled_legs(tmp_path):
    """The current sequential path has no sibling partial-fill journal contract."""

    manager, _broker, _journal, _lease, _alerts, _order = setup(tmp_path)
    del manager
    raise AssertionError("candidate 1 not implemented")


def test_candidate1_reconnect_mid_batch_marks_ambiguous_and_blocks_next_entry(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    broker.timeout = True
    first = replace(order, client_order_id="candidate1-reconnect")

    with pytest.raises(ExecutionPaused):
        manager.submit("candidate1-reconnect", first)

    assert journal.get(first.client_order_id)["execution_state"] == "ambiguous"
    with pytest.raises(ExecutionPaused):
        manager.submit("candidate1-next", replace(order, client_order_id="candidate1-next"))
    assert journal.get("candidate1-next") is None


def test_candidate1_next_entry_rejected_before_reconcile(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    broker.timeout = True
    first = replace(order, client_order_id="candidate1-reconcile")

    with pytest.raises(ExecutionPaused):
        manager.submit("candidate1-reconcile", first)
    assert journal.get(first.client_order_id)["execution_state"] == "ambiguous"

    with pytest.raises(ExecutionPaused):
        manager.submit("candidate1-next", replace(order, client_order_id="candidate1-next"))
    assert journal.get("candidate1-next") is None


def test_candidate1_staged_sibling_ambiguity_latches_pause_before_row(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    calls: dict[str, int] = {}
    pause_calls: list[str] = []
    original_pause = manager._pause

    def place(candidate):
        calls[candidate.client_order_id] = calls.get(candidate.client_order_id, 0) + 1
        if candidate.client_order_id.endswith("-tp2"):
            broker.timeout = True
        try:
            return broker.place_order(candidate)
        finally:
            broker.timeout = False

    broker.place_order_batch = place

    def pause(reason):
        first = not pause_calls
        pause_calls.append(reason)
        if first:
            assert reason == "order_outcome_ambiguous"
            assert journal.get(orders[1].client_order_id)["execution_state"] == "reserved"
        original_pause(reason)

    manager._pause = pause
    cycle_id = "tai-tv-candidate1-window-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    with pytest.raises(ExecutionPaused, match="requires reconciliation"):
        manager.submit_batch(cycle_id, orders)

    assert calls[orders[0].client_order_id] == 1
    assert journal.get(orders[1].client_order_id)["execution_state"] == "ambiguous"
    assert pause_calls[0] == "order_outcome_ambiguous"
    assert manager.paused


def test_candidate1_staged_siblings_successfully_submit_without_pause(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    cycle_id = "tai-tv-candidate1-success-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )
    broker.place_order_batch = broker.place_order

    receipts = manager.submit_batch(cycle_id, orders)

    assert all(receipts)
    assert journal.pause_reason() is None


def test_ambiguous_pause_survives_manager_restart_until_owner_resume(tmp_path):
    manager, broker, journal, _lease, _alerts, _order = setup(tmp_path)
    manager._pause("order_outcome_ambiguous")
    manager.shutdown()

    restarted = OrderManager(
        broker,
        journal,
        manager._execution_lease,
        manager._guardian_lease,
        manager._approve,
        manager._check_pnl,
        manager._alert,
        manager._control_source,
        manager._control_writer,
        manager._manage_positions,
    )
    restarted.startup()

    assert restarted.paused
    assert journal.pause_reason() == "order_outcome_ambiguous"
    with pytest.raises(ExecutionPaused, match="entries are paused"):
        restarted.submit("candidate1-restart", _order)

    restarted.resume()
    assert not restarted.paused
    assert journal.pause_reason() is None


def test_off_batch_path_uses_one_reconcile_and_one_guardian_approval_per_leg(tmp_path):
    approval_calls: list[tuple[str, str]] = []

    def approve(candidate, cycle):
        approval_calls.append((candidate.client_order_id, cycle))
        return BoundApproval(candidate, cycle, RiskDecision(True, candidate.size, (), ()))

    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path, approve=approve)
    broker.batch_submission_enabled = True
    broker.place_orders_batch = lambda candidates: tuple(
        broker.place_order(candidate) for candidate in candidates
    )
    manager._schedule_post_submit_verification = lambda: None
    reconcile_calls = 0
    original_reconcile = manager.reconcile

    def counted_reconcile():
        nonlocal reconcile_calls
        reconcile_calls += 1
        return original_reconcile()

    manager.reconcile = counted_reconcile
    manager._last_reconcile = None
    manager._entry_reconcile_required = True
    manager._has_submitted_entry = False
    manager._activity_since_reconcile = False
    cycle_id = "tai-tv-batch-counts-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    receipts = manager.submit_batch(cycle_id, orders)

    assert len(receipts) == 3
    assert reconcile_calls == 1
    assert approval_calls == [
        (candidate.client_order_id, bounded_leg_cycle_id(cycle_id, index))
        for index, candidate in enumerate(orders, start=1)
    ]


def test_disabled_runtime_batch_capability_keeps_sequential_submission(tmp_path):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    broker.batch_submission_enabled = False
    batch_called = False

    def forbidden(_orders):
        nonlocal batch_called
        batch_called = True
        raise AssertionError("disabled batch path was used")

    broker.place_orders_batch = forbidden
    calls: list[str] = []
    original = broker.place_order

    def counted(candidate):
        calls.append(candidate.client_order_id)
        return original(candidate)

    broker.place_order = counted
    cycle_id = "tai-tv-sequential-flag-off-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    assert all(manager.submit_batch(cycle_id, orders))
    assert batch_called is False
    assert calls == [candidate.client_order_id for candidate in orders]


def test_staged_three_leg_rejected_first_leg_does_not_send_siblings(tmp_path):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    calls: list[str] = []

    def place(candidate):
        calls.append(candidate.client_order_id)
        if candidate.client_order_id.endswith("-tp1"):
            raise OrderRejected("stop_rejected")
        return broker.place_order(candidate)

    broker.place_order_batch = place
    cycle_id = "tai-tv-staged-rejected-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    with pytest.raises(ExecutionPaused, match="stop_rejected"):
        manager.submit_batch(cycle_id, orders)

    assert calls == [orders[0].client_order_id]
    assert journal.get(orders[0].client_order_id)["execution_state"] == "rejected"
    assert journal.get(orders[1].client_order_id) is None
    assert journal.get(orders[2].client_order_id) is None


def test_staged_batch_checks_pnl_before_reserving_leg_one(tmp_path):
    state = {"fail": False}

    def refuse_pnl(_positions):
        if state["fail"]:
            raise RuntimeError("pnl snapshot unavailable")

    manager, broker, journal, _lease, alerts, order = setup(tmp_path, pnl=refuse_pnl)
    manager._staged_leg_submission = True
    state["fail"] = True
    cycle_id = "tai-tv-staged-pnl-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    with pytest.raises(ExecutionPaused):
        manager.submit_batch(cycle_id, orders)

    assert broker.calls == 0
    assert alerts[-1] == "broker_reconciliation_failed"
    assert all(journal.get(candidate.client_order_id) is None for candidate in orders)


def test_staged_sibling_definite_refusal_is_retried_once(tmp_path):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    calls: dict[str, int] = {}
    original = broker.place_order

    def place(candidate):
        calls[candidate.client_order_id] = calls.get(candidate.client_order_id, 0) + 1
        if candidate.client_order_id.endswith("-tp2") and calls[candidate.client_order_id] == 1:
            raise OrderRejected("temporary_refusal")
        return original(candidate)

    broker.place_order_batch = place
    cycle_id = "tai-tv-staged-retry-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    assert all(manager.submit_batch(cycle_id, orders))
    assert calls[orders[0].client_order_id] == 1
    assert sum(calls.values()) == 4
    assert calls[orders[2].client_order_id] == 1


@pytest.mark.parametrize(
    "cycle_id",
    (
        "tai-tv-20261216T011805-US100-retry",
        "tai-tv-20261216T011805-GOLD-retry",
    ),
)
def test_retry_leg_ids_are_bounded_and_distinct(cycle_id):
    ids = tuple(bounded_leg_cycle_id(cycle_id, index) for index in range(1, 4))
    assert all(len(client_id) <= 36 for client_id in ids)
    assert len(set(ids)) == 3


class NetworkDown(RuntimeError):
    """Looks like the Capital.com client's transport error: status_code is None."""

    def __init__(self, status_code=None):
        super().__init__("transport error")
        self.status_code = status_code


def _fast_retries(monkeypatch):
    monkeypatch.setattr("trader.execution.manager._TRANSIENT_RETRY_SECONDS", 0)


def test_transient_broker_errors_are_classified():
    from trader.execution.brokers.base import is_transient_broker_error

    assert is_transient_broker_error(NetworkDown())
    assert is_transient_broker_error(NetworkDown(503))
    assert is_transient_broker_error(NetworkDown(429))
    assert not is_transient_broker_error(NetworkDown(400))
    assert not is_transient_broker_error(NetworkDown(401))
    assert not is_transient_broker_error(ValueError("bad"))


def test_a_brief_network_error_is_retried_without_pausing(tmp_path, monkeypatch):
    _fast_retries(monkeypatch)
    manager, broker, journal, _lease, alerts, _order = setup(tmp_path)
    real = broker.get_positions
    failures = []

    def flaky():
        if len(failures) < 2:
            failures.append(1)
            raise NetworkDown()
        return real()

    broker.get_positions = flaky

    assert manager.reconcile() is True
    assert not manager.paused and not journal.is_paused()
    assert alerts == []


def test_a_lasting_network_error_pauses_itself_and_clears_when_the_broker_answers(
    tmp_path, monkeypatch
):
    from datetime import UTC, datetime, timedelta

    _fast_retries(monkeypatch)
    manager, broker, journal, _lease, alerts, _order = setup(tmp_path)
    real = broker.get_positions

    def down():
        raise NetworkDown()

    broker.get_positions = down

    assert manager.reconcile() is False
    assert manager.paused
    assert journal.pause_reason() == "broker_unreachable"
    assert alerts[-1] == "broker_unreachable"

    broker.get_positions = real
    manager.tick()  # inside the retry delay: nothing happens yet
    assert manager.paused
    manager._unreachable_retry_at = datetime.now(UTC) - timedelta(seconds=1)
    manager.tick()

    assert not manager.paused and not journal.is_paused()
    assert alerts[-1] == "broker_reachable_again"


def test_a_network_error_never_overwrites_a_stronger_pause(tmp_path, monkeypatch):
    _fast_retries(monkeypatch)
    manager, broker, journal, _lease, _alerts, _order = setup(tmp_path)
    journal.save_pause("order_outcome_ambiguous")
    real = broker.get_positions

    def down():
        raise NetworkDown()

    broker.get_positions = down
    assert manager.reconcile() is False
    assert journal.pause_reason() == "order_outcome_ambiguous"

    broker.get_positions = real
    assert manager.reconcile() is True
    assert journal.pause_reason() == "order_outcome_ambiguous"


def test_a_refusal_from_the_broker_still_latches_the_pause(tmp_path, monkeypatch):
    _fast_retries(monkeypatch)
    manager, broker, journal, _lease, alerts, _order = setup(tmp_path)

    def refused():
        raise NetworkDown(400)

    broker.get_positions = refused
    with pytest.raises(ExecutionPaused):
        manager.reconcile()
    assert journal.pause_reason() == "broker_reconciliation_failed"
    assert alerts[-1] == "broker_reconciliation_failed"


def test_an_entry_during_a_network_outage_is_skipped_without_a_latched_preflight_pause(
    tmp_path, monkeypatch
):
    from trader.execution.manager import BrokerUnreachable

    _fast_retries(monkeypatch)
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)

    def down():
        raise NetworkDown()

    broker.get_positions = down
    with pytest.raises(BrokerUnreachable):
        manager.submit("cycle-1", order)
    assert broker.calls == 0
    assert journal.pause_reason() == "broker_unreachable"


def _staged_orders(order, cycle_id):
    return tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )


def test_staged_batch_checks_pnl_even_with_a_healthy_overlapped_snapshot(tmp_path):
    state = {"fail": False}

    def pnl(_positions):
        if state["fail"]:
            raise RuntimeError("loss limit")

    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path, pnl=pnl)
    manager._staged_leg_submission = True
    cycle_id = "tai-tv-staged-pnl-future-US100"
    manager.start_entry_reconcile(cycle_id)
    assert manager._entry_reconcile_future.result()
    state["fail"] = True

    with pytest.raises(ExecutionPaused):
        manager.submit_batch(cycle_id, _staged_orders(order, cycle_id))

    assert broker.calls == 0


@pytest.mark.parametrize("earlier_cycle", [None, "tai-tv-earlier-US100"])
def test_staged_batch_needs_a_reconcile_for_this_cycle(tmp_path, earlier_cycle):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    if earlier_cycle is not None:
        manager.start_entry_reconcile(earlier_cycle)
        assert manager._entry_reconcile_future.result()
    manager.reconcile = lambda: False
    cycle_id = "tai-tv-staged-unreconciled-US100"

    with pytest.raises(ExecutionPaused):
        manager.submit_batch(cycle_id, _staged_orders(order, cycle_id))

    assert broker.calls == 0


@pytest.mark.parametrize("leg", [1, 2, 3])
def test_staged_batch_flattens_when_kill_latches_during_a_leg(tmp_path, leg):
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    manager._staged_leg_submission = True
    cycle_id = "tai-tv-staged-kill-US100"
    orders = _staged_orders(order, cycle_id)
    original = broker.place_order

    def place(candidate):
        if candidate.client_order_id == orders[leg - 1].client_order_id:
            journal.save_kill("external_kill")
        return original(candidate)

    broker.place_order_batch = place

    with pytest.raises(ExecutionPaused, match="control activated"):
        manager.submit_batch(cycle_id, orders)

    assert broker.get_positions() == ()


@pytest.mark.parametrize("lost_leg", [1, 2])
def test_kill_latched_when_ambiguous_sequential_leg_flattens_all_fills(tmp_path, lost_leg):
    redis = Redis()
    writer = RedisControlSource(redis)
    source = CompositeControlSource((FlagFileControlSource(tmp_path / "control"), writer))
    manager, broker, journal, _lease, _alerts, order = setup(
        tmp_path, control_source=source, control_writer=writer
    )
    original_place = broker.place_order
    calls = []

    def accepted_then_lost(request):
        receipt = original_place(request)
        calls.append(request)
        if len(calls) == lost_leg:
            writer.set(ControlMode.KILL)
            raise TimeoutError("reply lost after acceptance")
        return receipt

    broker.place_order = accepted_then_lost
    cycle_id = "tai-tv-sequential-kill-US100"
    orders = tuple(
        replace(
            order,
            client_order_id=bounded_leg_cycle_id(cycle_id, index),
            profit_level=Decimal(str(103 + index)),
        )
        for index in range(1, 4)
    )

    with pytest.raises(ExecutionPaused):
        manager.submit_batch(cycle_id, orders)

    assert len(calls) == lost_leg
    assert broker.get_positions() == ()
    assert journal.is_killed()
