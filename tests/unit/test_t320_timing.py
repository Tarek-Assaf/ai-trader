"""T-320: every stage in the timing logs measures its own step (fake clock)."""

from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace

from test_order_manager import setup
from test_tai_demo import Gateway, _external_runner

import trader.execution.manager as manager_module
import trader.experiments.tai_demo as tai_module
from trader.execution.brokers.base import Direction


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
        "guardian_ms=200.0 ",
        "reservation_ms=30.0 ",
        "broker_ms=400.0 ",
        "receipt_validation_ms=0.0 ",
        "journal_ms=50.0 ",
        "post_submit_verification_ms=100.0 ",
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
    assert "post_submit_verification_ms=100.0 " in line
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
