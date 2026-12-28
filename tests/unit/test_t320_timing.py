"""T-320: every stage in the timing logs measures its own step (fake clock)."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from threading import Event
from time import sleep
from types import SimpleNamespace

import pytest
from test_order_manager import setup
from test_tai_demo import Gateway, _external_runner

import trader.execution.manager as manager_module
import trader.experiments.tai_demo as tai_module
from trader.execution.brokers.base import Direction
from trader.execution.manager import ExecutionPaused


class Clock:
    now = 100.0

    def __call__(self) -> float:
        return self.now

    def slow(self, function, seconds: float):
        def wrapped(*args, **kwargs):
            self.now += seconds
            return function(*args, **kwargs)

        return wrapped


def _fake_time(monkeypatch, module) -> Clock:
    clock = Clock()
    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=clock, perf_counter=clock))
    return clock


def _line(caplog, prefix: str) -> str:
    return next(r.getMessage() for r in caplog.records if r.getMessage().startswith(prefix))


def test_manager_stages_measure_their_own_step(tmp_path, caplog, monkeypatch):
    clock = _fake_time(monkeypatch, manager_module)
    manager, broker, journal, _lease, _alerts, order = setup(tmp_path)
    manager.reconcile = clock.slow(manager.reconcile, 0.1)
    manager._approve = clock.slow(manager._approve, 0.2)
    journal.reserve = clock.slow(journal.reserve, 0.03)
    broker.place_order = clock.slow(broker.place_order, 0.4)
    journal.mark = clock.slow(journal.mark, 0.05)
    manager.set_alert_received_at("cycle-1", clock.now - 1)
    caplog.set_level("INFO", logger="trader.execution.manager")

    assert manager.submit("cycle-1", order) is not None

    line = _line(caplog, "order submit timing")
    for stage in (
        "reconcile_ms=100.0 ",
        "client_order_id=cycle-1-tp1",
        "operation_class=entry",
        "guardian_ms=200.0 ",
        "reservation_ms=30.0 ",
        "broker_ms=400.0 ",
        "receipt_validation_ms=0.0 ",
        "journal_ms=50.0 ",
        "verification_schedule_ms=100.0 ",
        "total_ms=880.0 ",
        "alert_to_entry_ms=1880.0",
    ):
        assert stage in line


def test_three_leg_group_logs_verification_and_alert_time(tmp_path, caplog, monkeypatch):
    clock = _fake_time(monkeypatch, manager_module)
    manager, _broker, _journal, _lease, _alerts, order = setup(tmp_path)
    manager.reconcile = clock.slow(manager.reconcile, 0.1)
    manager.set_alert_received_at("cycle-1", clock.now - 1)
    caplog.set_level("INFO", logger="trader.execution.manager")
    legs = tuple(replace(order, client_order_id=f"cycle-1-tp{i}") for i in (1, 2, 3))

    assert len(manager.submit_batch("cycle-1", legs)) == 3

    line = _line(caplog, "batch order submit timing")
    assert "reconcile_before_ms=100.0 " in line
    assert "client_order_id=null" in line
    assert "operation_class=entry" in line
    assert "verification_schedule_ms=100.0 " in line
    assert "alert_to_entry_ms=1200.0" in line
    assert not manager._alert_received_at


def test_runner_stages_add_up_to_the_alert_total(caplog, monkeypatch):
    clock = _fake_time(monkeypatch, tai_module)
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    tai._positions.get_positions = clock.slow(tai._positions.get_positions, 0.2)
    tai._build_order = clock.slow(tai._build_order, 0.03)
    manager.submit = clock.slow(manager.submit, 0.4)
    tai._persist_state = clock.slow(tai._persist_state, 0.05)
    tai._send_alert = clock.slow(tai._send_alert, 0.06)
    caplog.set_level("INFO", logger="trader.experiments.tai_demo")

    outcome = tai.on_external_signal(Direction.BUY, alert_received_at=clock.now - 1, parse_ms=2)

    assert outcome.reason == "entry_submitted"
    assert "positions_and_journal_ms=250.0 " in _line(caplog, "tradingview handling timing")
    line = _line(caplog, "tradingview stage timing")
    for stage in (
        "handling_ms=1250.0 ",
        "sizing_ms=30.0 ",
        "pre_submit_ms=0.0 ",
        "submit_call_ms=400.0 ",
        "journal_ms=50.0 ",
        "telegram_ms=60.0 ",
        "total_ms=1790.0 ",
    ):
        assert stage in line
    assert manager.submits[0][1].size > Decimal("0")


def test_fresh_reconcile_is_skipped_after_the_first_entry(tmp_path, monkeypatch):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    first = manager.submit("cycle-1", order)
    assert first is not None
    manager._wait_for_post_submit_verification()
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)

    calls = 0
    reconcile = manager.reconcile

    def counted_reconcile():
        nonlocal calls
        calls += 1
        return reconcile()

    monkeypatch.setattr(manager, "reconcile", counted_reconcile)
    second = manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))

    assert second is not None
    assert calls == 0
    assert broker.calls == 2


def test_order_activity_invalidates_the_reconcile_shortcut(tmp_path, monkeypatch):
    manager, _broker, _journal, _lease, _alerts, order = setup(tmp_path)
    assert manager.submit("cycle-1", order) is not None
    manager._wait_for_post_submit_verification()
    manager._activity_since_reconcile = True
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)

    calls = 0
    reconcile = manager.reconcile

    def counted_reconcile():
        nonlocal calls
        calls += 1
        return reconcile()

    monkeypatch.setattr(manager, "reconcile", counted_reconcile)
    assert manager.submit("cycle-2", replace(order, client_order_id="cycle-2")) is not None
    assert calls == 1


def test_entry_waits_for_verifier_after_check_then_lock_race(tmp_path, monkeypatch):
    """A verifier scheduled after the initial check must still gate entry."""

    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    release = Event()
    verifier_started = Event()
    broker_called = Event()
    executor = ThreadPoolExecutor(max_workers=1)
    original_wait = manager._wait_for_post_submit_verification
    scheduled = False

    def verification():
        verifier_started.set()
        release.wait(timeout=2)
        return manager.reconcile()

    def delayed_wait():
        nonlocal scheduled
        if not scheduled:
            scheduled = True
            manager._post_submit_future = executor.submit(verification)
            assert verifier_started.wait(timeout=1)
            return
        original_wait()

    original_place = broker.place_order

    def tracked_place(value):
        broker_called.set()
        return original_place(value)

    monkeypatch.setattr(manager, "_wait_for_post_submit_verification", delayed_wait)
    monkeypatch.setattr(broker, "place_order", tracked_place)
    try:
        result = []

        def run():
            result.append(manager.submit("cycle-1", order))

        with ThreadPoolExecutor(max_workers=1) as caller:
            future = caller.submit(run)
            assert verifier_started.wait(timeout=1)
            sleep(0.05)
            assert not broker_called.is_set()
            release.set()
            future.result(timeout=2)
        assert result and result[0] is not None
        assert broker_called.is_set()
    finally:
        release.set()
        executor.shutdown(wait=True)


def test_broker_activity_hook_does_not_wait_for_reconcile_mutex(tmp_path):
    """Exit invalidation must stay non-blocking while reconciliation reads the broker."""

    manager, broker, _journal, _lease, _alerts, _order = setup(tmp_path)
    started = Event()
    release = Event()
    original_positions = broker.get_positions

    def blocked_positions():
        started.set()
        release.wait(timeout=2)
        return original_positions()

    broker.get_positions = blocked_positions
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(manager.reconcile)
        assert started.wait(timeout=1)
        started_at = manager_module.time.perf_counter()
        manager.note_broker_activity()
        elapsed = manager_module.time.perf_counter() - started_at
        assert elapsed < 0.1
        release.set()
        assert future.result(timeout=2)


def test_activity_during_reconcile_keeps_shortcut_invalidated(tmp_path):
    """A close/stop generation that lands during a snapshot cannot be cleared."""

    manager, broker, _journal, _lease, _alerts, _order = setup(tmp_path)
    started = Event()
    release = Event()
    original_positions = broker.get_positions

    def blocked_positions():
        started.set()
        release.wait(timeout=2)
        return original_positions()

    broker.get_positions = blocked_positions
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(manager.reconcile)
        assert started.wait(timeout=1)
        manager.note_broker_activity()
        release.set()
        assert future.result(timeout=2)
    assert manager._activity_since_reconcile


def test_activity_right_after_generation_compare_is_not_lost(tmp_path):
    manager, *_ = setup(tmp_path)

    class HookingLock:
        def __init__(self):
            self.lock, self.releases = manager_module.threading.Lock(), 0

        def __enter__(self):
            self.lock.acquire()

        def __exit__(self, *exc):
            self.lock.release()
            self.releases += 1
            if self.releases == 2:  # first moment after the compare leaves the lock
                manager.note_broker_activity()

    manager._activity_lock = HookingLock()
    assert manager.reconcile()
    assert manager._activity_since_reconcile


def test_batch_fallback_never_waits_on_verifier_while_holding_mutex(tmp_path, monkeypatch):
    """The no-batch fallback must not deadlock its verifier worker."""

    manager, _broker, _journal, _lease, _alerts, order = setup(tmp_path)
    release = Event()
    verifier_started = Event()
    executor = ThreadPoolExecutor(max_workers=1)
    original_wait = manager._wait_for_post_submit_verification
    scheduled = False

    def verification():
        verifier_started.set()
        release.wait(timeout=2)
        return manager.reconcile()

    def delayed_wait():
        nonlocal scheduled
        if not scheduled:
            scheduled = True
            manager._post_submit_future = executor.submit(verification)
            assert verifier_started.wait(timeout=1)
            return
        original_wait()

    monkeypatch.setattr(manager, "_wait_for_post_submit_verification", delayed_wait)
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)
    legs = tuple(replace(order, client_order_id=f"cycle-1-tp{i}") for i in (1, 2, 3))
    try:
        release_later = ThreadPoolExecutor(max_workers=1)
        release_later.submit(lambda: (sleep(0.1), release.set()))
        with ThreadPoolExecutor(max_workers=1) as caller:
            result = caller.submit(manager.submit_batch, "cycle-1", legs).result(timeout=2)
        assert len(result) == 3
        release_later.shutdown(wait=True)
    finally:
        release.set()
        executor.shutdown(wait=True)


def test_unresolved_intent_forces_reconcile_instead_of_shortcut(tmp_path, monkeypatch):
    manager, _broker, journal, _lease, _alerts, order = setup(tmp_path)
    assert manager.submit("cycle-1", order) is not None
    manager._wait_for_post_submit_verification()
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)
    pending = replace(order, client_order_id="cycle-pending")
    assert journal.reserve("cycle-pending", pending)
    calls = 0
    original = manager.reconcile

    def counted():
        nonlocal calls
        calls += 1
        return original()

    monkeypatch.setattr(manager, "reconcile", counted)
    with pytest.raises(ExecutionPaused, match="entry preflight failed"):
        manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))
    assert calls == 1


def test_stale_snapshot_forces_reconcile(tmp_path, monkeypatch):
    manager, _broker, _journal, _lease, _alerts, order = setup(tmp_path)
    assert manager.submit("cycle-1", order) is not None
    manager._wait_for_post_submit_verification()
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)
    manager._last_reconcile = manager._last_reconcile - manager._interval
    calls = 0
    original = manager.reconcile

    def counted():
        nonlocal calls
        calls += 1
        return original()

    monkeypatch.setattr(manager, "reconcile", counted)
    assert manager.submit("cycle-2", replace(order, client_order_id="cycle-2")) is not None
    assert calls == 1


def test_batch_broker_path_skips_only_when_snapshot_is_fresh(tmp_path, monkeypatch):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)

    def place_orders_batch(orders):
        return tuple(broker.place_order(value) for value in orders)

    broker.place_orders_batch = place_orders_batch
    monkeypatch.setattr(manager, "_schedule_post_submit_verification", lambda: None)
    legs = tuple(replace(order, client_order_id=f"cycle-1-tp{i}") for i in (1, 2, 3))
    assert len(manager.submit_batch("cycle-1", legs)) == 3
    # A successful quiet reconciliation makes the next batch eligible for the
    # shortcut; the submission itself correctly invalidates the prior snapshot.
    assert manager.reconcile()
    calls = 0
    original = manager.reconcile

    def counted():
        nonlocal calls
        calls += 1
        return original()

    monkeypatch.setattr(manager, "reconcile", counted)
    next_legs = tuple(replace(order, client_order_id=f"cycle-2-tp{i}") for i in (1, 2, 3))
    assert len(manager.submit_batch("cycle-2", next_legs)) == 3
    assert calls == 0
    manager.note_broker_activity()
    final_legs = tuple(replace(order, client_order_id=f"cycle-3-tp{i}") for i in (1, 2, 3))
    assert len(manager.submit_batch("cycle-3", final_legs)) == 3
    assert calls == 1


def _controlled_verifier(manager, monkeypatch, release):
    executor = ThreadPoolExecutor(max_workers=1)
    started = Event()

    def verification():
        started.set()
        release.wait(timeout=2)
        return manager._run_post_submit_verification()

    def schedule():
        manager._post_submit_future = executor.submit(verification)

    monkeypatch.setattr(manager, "_schedule_post_submit_verification", schedule)
    return executor, started


def test_post_submit_reconcile_exception_pauses_and_blocks_next_entry(tmp_path, monkeypatch):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    release = Event()
    executor, started = _controlled_verifier(manager, monkeypatch, release)
    try:
        assert manager.submit("cycle-1", order) is not None
        assert started.wait(timeout=1)

        def failing_positions():
            raise RuntimeError("snapshot unavailable")

        monkeypatch.setattr(broker, "get_positions", failing_positions)
        release.set()
        manager._wait_for_post_submit_verification()
        assert manager.paused
        with pytest.raises(ExecutionPaused):
            manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))
    finally:
        release.set()
        executor.shutdown(wait=True)


def test_post_submit_reconcile_mismatch_pauses_and_blocks_next_entry(tmp_path, monkeypatch):
    manager, broker, _journal, _lease, _alerts, order = setup(tmp_path)
    release = Event()
    executor, started = _controlled_verifier(manager, monkeypatch, release)
    try:
        assert manager.submit("cycle-1", order) is not None
        assert started.wait(timeout=1)
        broker.working_orders.append({"workingOrderData": {"dealId": "unexpected"}})
        release.set()
        manager._wait_for_post_submit_verification()
        assert manager.paused
        with pytest.raises(ExecutionPaused):
            manager.submit("cycle-2", replace(order, client_order_id="cycle-2"))
    finally:
        release.set()
        executor.shutdown(wait=True)
