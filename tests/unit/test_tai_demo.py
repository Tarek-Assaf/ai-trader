from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from trader.execution.brokers.base import Direction, OrderReceipt, OrderRequest, Position
from trader.execution.control import ControlMode
from trader.execution.manager import ExecutionPaused
from trader.experiments.start_balance import StartBalanceStore
from trader.experiments.tai_demo import (
    ClosedBar,
    TaiDemoRefused,
    TaiDemoRunner,
    TaiDemoSettings,
    TaiInstrumentRules,
    TaiSignal,
    _ManagedPosition,
)
from trader.experiments.tai_wiring import TaiMinuteBar, ThreeMinuteBarBuilder
from trader.reports.market_context import build_market_context


class Control:
    def __init__(self, mode=ControlMode.RUN):
        self.mode = mode

    def read(self):
        return self.mode


class Gateway:
    def __init__(self):
        self.positions = []
        self.get_positions_calls = 0
        self.partial = []
        self.modified = []
        self.closed = []

    def get_positions(self):
        self.get_positions_calls += 1
        return tuple(self.positions)

    def modify_position(self, deal_id, *, stop_level, profit_level=None):
        self.modified.append((deal_id, stop_level, profit_level))
        return "modified"

    def close_position(self, deal_id):
        self.closed.append(deal_id)
        self.positions = [p for p in self.positions if p.deal_id != deal_id]
        return "closed"

    def close_partial(self, deal_id, size):
        self.partial.append((deal_id, size))
        return "partial"


class Manager:
    def __init__(self, gateway, veto=False):
        self.gateway = gateway
        self.veto = veto
        self.raises = None
        self.submits = []
        self.guardian_inputs = []
        self.broker_activity_calls = 0

    def note_broker_activity(self):
        self.broker_activity_calls += 1

    def submit(self, cycle_id, order):
        self.submits.append((cycle_id, order))
        # The order request is the complete input crossing the Guardian boundary.
        self.guardian_inputs.append(
            (
                cycle_id,
                order.epic,
                order.direction,
                order.size,
                order.reference_price,
                order.stop_level,
                order.profit_level,
            )
        )
        if self.raises is not None:
            raise self.raises
        if self.veto:
            return None
        position = Position(
            "deal-1",
            order.epic,
            order.direction,
            order.size,
            order.reference_price,
            order.stop_level,
            order.profit_level,
        )
        self.gateway.positions.append(position)
        return OrderReceipt(cycle_id, "ref-1", position.deal_id, position)


def bar(price="100", *, high="100", low="100", closed=True, market_open=True, in_break=False):
    return ClosedBar(
        datetime(2026, 10, 19, 8, 0, tzinfo=UTC),
        "NSXUSD",
        Decimal(price),
        Decimal(high),
        Decimal(low),
        Decimal(price),
        closed=closed,
        market_open=market_open,
        in_break=in_break,
    )


def runner(
    gateway,
    control=None,
    veto=False,
    journal=None,
    alerts=None,
    signal_provider=None,
    three_legs=False,
    direction=Direction.BUY,
    **kwargs,
):
    manager = Manager(gateway, veto=veto)
    signal = TaiSignal(
        direction,
        Decimal("100"),
        Decimal("99") if direction is Direction.BUY else Decimal("101"),
    )
    return TaiDemoRunner(
        settings=TaiDemoSettings("demo", "paper", False, True, three_legs=three_legs),
        order_manager=manager,
        position_gateway=gateway,
        signal_provider=signal_provider or (lambda _bar: signal),
        order_factory=lambda signal, cycle_id: OrderRequest(
            cycle_id,
            "NSXUSD",
            signal.direction,
            Decimal("3"),
            signal.entry,
            signal.stop,
            signal.levels()[2],
        ),
        control=control or Control(),
        journal=journal,
        alert=(alerts.append if alerts is not None else None),
        **kwargs,
    ), manager


def test_three_flag_guard_refuses_every_unsafe_combination():
    for values in (
        ("live", "paper", False),
        ("demo", "auto", False),
        ("demo", "paper", True),
        ("demo", "paper", False),
    ):
        with pytest.raises(TaiDemoRefused):
            TaiDemoRunner(
                settings=TaiDemoSettings(*values, False),
                order_manager=object(),
                position_gateway=object(),
                signal_provider=lambda _: None,
                order_factory=lambda *_: None,
                control=Control(),
            )


def _spread_rules(*, bid: str | None, ask: str | None, tick: str = "1") -> TaiInstrumentRules:
    return TaiInstrumentRules(
        Decimal("0.1"),
        Decimal("0.1"),
        Decimal("1"),
        Decimal(tick),
        Decimal("1"),
        Decimal("1"),
        bid=Decimal(bid) if bid is not None else None,
        ask=Decimal(ask) if ask is not None else None,
    )


def test_spread_guard_refuses_wide_quote_and_throttles_alert() -> None:
    gateway = Gateway()
    journal = []
    alerts = []
    tai, manager = runner(
        gateway,
        journal=journal.append,
        alerts=alerts,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="103"),
    )
    first = tai.on_bar(bar())
    second = tai.on_bar(bar())
    assert first.action == second.action == "REJECTED"
    assert first.reason == second.reason == "spread_too_wide"
    assert manager.submits == []
    refusal = [event for event in journal if event.get("event") == "order_refused"]
    assert refusal[0]["spread"] == Decimal("3")
    assert refusal[0]["spread_limit"] == Decimal("2")
    assert len(alerts) == 1


def test_spread_guard_allows_exact_limit() -> None:
    gateway = Gateway()
    tai, manager = runner(
        gateway,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="102"),
    )
    result = tai.on_bar(bar())
    assert result.action == "SUBMITTED"
    assert manager.submits


def test_spread_guard_refuses_missing_quote() -> None:
    gateway = Gateway()
    journal = []
    alerts = []
    tai, manager = runner(
        gateway,
        journal=journal.append,
        alerts=alerts,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid=None, ask=None),
    )
    result = tai.on_bar(bar())
    assert result.action == "REJECTED"
    assert result.reason == "spread_quote_unavailable"
    assert manager.submits == []
    assert any(event.get("reason") == "spread_quote_unavailable" for event in journal)
    assert len(alerts) == 1


def test_spread_guard_records_dry_run_refusal() -> None:
    gateway = Gateway()
    journal = []
    tai, manager = runner(
        gateway,
        journal=journal.append,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="103"),
        dry_run=True,
    )
    result = tai.on_bar(bar())
    assert result.action == "REJECTED"
    assert result.reason == "spread_too_wide"
    assert manager.submits == []
    assert any(event.get("event") == "order_refused" for event in journal)


def test_entry_routes_through_order_manager_and_enforces_one_position():
    gateway = Gateway()
    runner_instance, manager = runner(gateway)
    first = runner_instance.on_bar(bar())
    second = runner_instance.on_bar(bar())
    assert first.action == "SUBMITTED"
    assert second.reason == "one_position_rule"
    assert len(manager.submits) == 1


def test_guardian_veto_and_market_closed_are_journaled_without_entry():
    events = []
    gateway = Gateway()
    veto_runner, manager = runner(gateway, veto=True, journal=events.append)
    assert veto_runner.on_bar(bar()).reason == "guardian_veto"
    assert len(manager.submits) == 1
    closed = runner(Gateway(), journal=events.append)[0]
    assert closed.on_bar(bar(closed=False)).reason == "bar_not_closed"
    assert any(event["event"] == "guardian_veto" for event in events)
    blocked = runner(Gateway())[0]
    assert blocked.on_bar(bar(market_open=False)).reason == "market_closed_or_blackout"


def test_paused_order_manager_reason_reaches_alert_and_journal():
    events = []
    alerts = []
    tai, manager = runner(Gateway(), journal=events.append, alerts=alerts)
    manager.raises = ExecutionPaused("execution lease is unavailable")
    result = tai.on_bar(bar())
    assert result.reason == "guardian_veto"
    assert any(
        event["event"] == "guardian_veto" and event["reason"] == "execution lease is unavailable"
        for event in events
    )
    assert any("execution lease is unavailable" in alert for alert in alerts)


def test_outcome_telemetry_counts_reasons_entries_and_exits():
    gateway = Gateway()
    no_signal, _ = runner(gateway, signal_provider=lambda _bar: None)
    no_signal.on_bar(bar(closed=False))
    no_signal.on_bar(bar(market_open=False))
    no_signal.on_bar(bar())
    no_signal.on_bar(bar(in_break=True))
    counts = no_signal.health_snapshot()["NSXUSD"]
    assert counts["evaluated"] == 4
    assert counts["stale_or_incomplete"] == 1
    assert counts["market_closed_or_break"] == 2
    assert counts["no_signal"] == 1
    assert counts["refused"] == {}

    refused, _ = runner(
        Gateway(),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="103"),
    )
    assert refused.on_bar(bar()).reason == "spread_too_wide"
    assert refused.health_snapshot()["NSXUSD"]["refused"] == {"spread_too_wide": 1}

    live_gateway = Gateway()
    live, _ = runner(live_gateway)
    assert live.on_bar(bar()).action == "SUBMITTED"
    assert live.on_bar(bar(high="103")).action == "SUBMITTED"
    live_counts = live.health_snapshot()["NSXUSD"]
    assert live_counts["entry"] == 2
    assert live_counts["exit"] == 1


def test_each_outcome_has_deterministic_bar_audit() -> None:
    events = []
    tai, _ = runner(
        Gateway(),
        journal=events.append,
        signal_provider=lambda _bar: None,
    )

    result = tai.on_bar(bar())

    decisions = [event for event in events if event.get("event") == "decision"]
    assert len(decisions) == 1
    assert decisions[0]["action"] == result.action == "NO_TRADE"
    assert decisions[0]["reason"] == result.reason == "no_signal"
    assert decisions[0]["bar_fingerprint"]
    assert decisions[0]["at"] == bar().at.isoformat()
    assert decisions[0]["epic"] == "NSXUSD"


def test_screenshot_bar_and_live_builder_have_identical_decision_audit() -> None:
    """A TradingView-shaped 3M bar and recorder-built bar must decide identically."""
    at = datetime(2026, 10, 19, 8, 0, tzinfo=UTC)
    screenshot_bar = ClosedBar(
        at,
        "NSXUSD",
        Decimal("100"),
        Decimal("103"),
        Decimal("99"),
        Decimal("102"),
        volume=Decimal("3"),
    )
    live_bar = ThreeMinuteBarBuilder("NSXUSD").extend(
        (
            TaiMinuteBar(
                at,
                "NSXUSD",
                Decimal("100"),
                Decimal("101"),
                Decimal("99"),
                Decimal("100.5"),
                volume=Decimal("1"),
            ),
            TaiMinuteBar(
                at + timedelta(minutes=1),
                "NSXUSD",
                Decimal("100.5"),
                Decimal("103"),
                Decimal("100"),
                Decimal("102"),
                volume=Decimal("1"),
            ),
            TaiMinuteBar(
                at + timedelta(minutes=2),
                "NSXUSD",
                Decimal("102"),
                Decimal("102.5"),
                Decimal("101"),
                Decimal("102"),
                volume=Decimal("1"),
            ),
        )
    )
    assert live_bar == (screenshot_bar,)

    screenshot_events: list[dict[str, object]] = []
    live_events: list[dict[str, object]] = []
    screenshot_runner, _ = runner(Gateway(), journal=screenshot_events.append)
    live_runner, _ = runner(Gateway(), journal=live_events.append)
    screenshot_outcome = screenshot_runner.on_bar(screenshot_bar)
    live_outcome = live_runner.on_bar(live_bar[0])

    screenshot_decision = next(
        event for event in screenshot_events if event.get("event") == "decision"
    )
    live_decision = next(event for event in live_events if event.get("event") == "decision")
    assert (screenshot_outcome.action, screenshot_outcome.reason) == (
        live_outcome.action,
        live_outcome.reason,
    )
    assert screenshot_decision["bar_fingerprint"] == live_decision["bar_fingerprint"]


def test_kill_flattens_and_alerts():
    gateway = Gateway()
    control = Control(ControlMode.RUN)
    alerts = []
    runner_instance, manager = runner(gateway, control=control, alerts=alerts)
    assert runner_instance.on_bar(bar()).action == "SUBMITTED"
    control.mode = ControlMode.KILL
    runner_instance.on_bar(bar())
    assert any("kill switch" in alert for alert in alerts)
    assert manager.broker_activity_calls == 2


def test_scale_out_and_stop_to_entry_bookkeeping():
    gateway = Gateway()
    runner_instance, _ = runner(gateway)
    runner_instance.on_bar(bar())
    assert runner_instance.on_bar(bar(high="101")).reason == "one_position_rule"
    assert gateway.partial == []
    assert gateway.modified == [("deal-1", Decimal("99.9"), Decimal("103"))]
    runner_instance.on_bar(bar(high="102"))
    assert gateway.partial == []
    runner_instance.on_bar(bar(high="103"))
    assert gateway.closed == ["deal-1"]


def test_lifecycle_snapshots_are_keyed_to_deal_and_never_infer_stop_or_close():
    gateway = Gateway()
    journal: list[dict[str, object]] = []
    runner_instance, _ = runner(gateway, journal=journal.append)

    assert runner_instance.on_bar(bar()).action == "SUBMITTED"
    runner_instance.on_bar(bar(high="101"))
    runner_instance.on_bar(bar(high="103"))

    snapshots = [event for event in journal if event.get("event") == "broker_position_snapshot"][:4]
    assert [event["snapshot_phase"] for event in snapshots] == [
        "entry",
        "stop_move",
        "close_request",
        "close_confirmed",
    ]
    assert all(event["cycle_id"] and event["deal_id"] == "deal-1" for event in snapshots)
    entry, stop_move, close_request, close_confirmed = snapshots
    assert entry["broker_present"] is True
    assert entry["broker_stop_level"] == "99"
    assert stop_move["requested_stop"] == "99.9"
    # The fake gateway deliberately does not mutate its position on modify; the
    # snapshot therefore records broker truth rather than claiming the request won.
    assert stop_move["broker_stop_level"] == "99"
    assert close_request["broker_present"] is True
    assert close_confirmed["broker_present"] is False


def test_target_close_keeps_final_retention_path_after_managed_state_is_removed():
    gateway = Gateway()
    journal: list[dict[str, object]] = []
    instance, _ = runner(gateway, journal=journal.append)

    assert instance.on_bar(bar()).action == "SUBMITTED"
    instance._managed["deal-1"].retention["signal_bar"] = {"at": bar().at.isoformat()}
    instance.on_bar(bar(high="103"))

    exit_event = next(event for event in journal if event.get("event") == "exit")
    retained = exit_event["trade_retention"]
    assert isinstance(retained, dict)
    assert retained["candle_path"]


def test_broker_reconciliation_close_keeps_retention_for_break_even_autopsy():
    gateway = Gateway()
    journal: list[dict[str, object]] = []
    instance, _ = runner(gateway, journal=journal.append)

    assert instance.on_bar(bar()).action == "SUBMITTED"
    instance._managed["deal-1"].retention["signal_bar"] = {"at": bar().at.isoformat()}
    instance.on_bar(bar(high="101"))  # TP1 and break-even protection
    gateway.positions.clear()  # broker closes the protected position later
    instance.on_bar(bar())

    close_event = next(event for event in journal if event.get("event") == "reconcile_closed")
    retained = close_event["trade_retention"]
    assert isinstance(retained, dict)
    assert retained["candle_path"]


def test_runtime_rebuild_restores_open_position_management():
    gateway = Gateway()
    first, _ = runner(gateway)
    assert first.on_bar(bar()).action == "SUBMITTED"

    second, manager = runner(gateway)
    restored = TaiDemoRunner(
        settings=second.settings,
        order_manager=manager,
        position_gateway=gateway,
        signal_provider=second._signal,
        order_factory=second._order_factory,
        control=second._control,
        managed_state=first.snapshot_state(),
    )
    assert restored.on_bar(bar()).reason == "one_position_rule"
    assert manager.submits == []
    restored.on_bar(bar(high="103"))
    assert gateway.closed == ["deal-1"]


def _sizing_runner(balance, start="1000"):
    gateway = Gateway()
    manager = Manager(gateway)
    return TaiDemoRunner(
        settings=TaiDemoSettings("demo", "paper", False, True, start_balance=Decimal(start)),
        order_manager=manager,
        position_gateway=gateway,
        signal_provider=lambda _bar: None,
        order_factory=lambda *_: None,
        control=Control(),
        balance_provider=lambda: Decimal(balance),
    )


def test_lot_is_base_at_start_and_grows_proportionally_with_balance():
    rules = TaiInstrumentRules(Decimal("0.01"), Decimal("0.01"))
    assert _sizing_runner("1000")._requested_size(rules) == Decimal("0.10")
    assert _sizing_runner("1100")._requested_size(rules) == Decimal("0.11")
    assert _sizing_runner("1500")._requested_size(rules) == Decimal("0.15")
    # start 10,999.80 (owner demo) must trade exactly 0.1 at the start
    assert _sizing_runner("10999.80", "10999.80")._requested_size(rules) == Decimal("0.10")


def test_lot_never_below_base_and_rounds_down_to_step():
    rules = TaiInstrumentRules(Decimal("0.01"), Decimal("0.05"))
    assert _sizing_runner("500")._requested_size(rules) == Decimal("0.10")
    assert _sizing_runner("1190")._requested_size(rules) == Decimal("0.10")
    assert _sizing_runner("1200")._requested_size(rules) == Decimal("0.10")
    assert _sizing_runner("1500")._requested_size(rules) == Decimal("0.15")


def test_lot_below_broker_minimum_is_refused():
    rules = TaiInstrumentRules(Decimal("0.2"), Decimal("0.1"))
    with pytest.raises(TaiDemoRefused, match="below the broker minimum"):
        _sizing_runner("1000")._requested_size(rules)


def test_missing_balance_provider_is_refused_when_rules_are_available():
    instance, _ = runner(Gateway())
    with pytest.raises(TaiDemoRefused, match="balance provider is required"):
        instance._requested_size(TaiInstrumentRules(Decimal("0.1"), Decimal("0.1")))


def test_unset_start_balance_means_automatic_not_a_startup_refusal():
    class Cfg:
        broker_env = "demo"
        trading_mode = "paper"
        live_trading_enabled = False
        tai_demo_experiment = True
        tai_demo_base_lot = "0.1"
        tai_demo_start_balance = "0"

    assert TaiDemoSettings.from_settings(Cfg()).start_balance == Decimal("0")


def test_missing_start_balance_uses_the_standard_new_account_baseline():
    class Cfg:
        broker_env = "demo"
        trading_mode = "paper"
        live_trading_enabled = False
        tai_demo_experiment = True
        tai_demo_base_lot = "0.1"

    assert TaiDemoSettings.from_settings(Cfg()).start_balance == Decimal("1000")


def test_three_leg_mode_is_explicitly_configurable():
    class Cfg:
        broker_env = "demo"
        trading_mode = "paper"
        live_trading_enabled = False
        tai_demo_experiment = True
        tai_demo_base_lot = "0.1"
        tai_demo_three_legs = True

    assert TaiDemoSettings.from_settings(Cfg()).three_legs is True


def test_three_leg_sizing_preserves_total_and_uses_40_30_30():
    rules = TaiInstrumentRules(Decimal("0.001"), Decimal("0.001"))
    assert TaiDemoRunner._split_leg_sizes(Decimal("1"), rules) == (
        Decimal("0.400"),
        Decimal("0.300"),
        Decimal("0.300"),
    )


def test_three_leg_sizing_refuses_when_a_leg_is_below_minimum():
    rules = TaiInstrumentRules(Decimal("0.1"), Decimal("0.1"))
    with pytest.raises(ExecutionPaused, match="three-leg sizing"):
        TaiDemoRunner._split_leg_sizes(Decimal("0.2"), rules)


def _automatic_runner(balance, store, alerts=None, journal=None):
    gateway = Gateway()
    return TaiDemoRunner(
        settings=TaiDemoSettings("demo", "paper", False, True, start_balance=Decimal("0")),
        order_manager=Manager(gateway),
        position_gateway=gateway,
        signal_provider=lambda _bar: None,
        order_factory=lambda *_: None,
        control=Control(),
        balance_provider=lambda: Decimal(balance),
        alert=(alerts.append if alerts is not None else None),
        journal=journal,
        start_balance_store=store,
    )


RULES = TaiInstrumentRules(Decimal("0.01"), Decimal("0.01"))


def test_automatic_start_balance_is_recorded_on_first_sizing_and_trades_the_base_lot(tmp_path):
    store = StartBalanceStore(tmp_path / "start.json")
    alerts, events = [], []
    instance = _automatic_runner("20987.63", store, alerts, events.append)
    assert instance._requested_size(RULES) == Decimal("0.10")
    assert store.get() == Decimal("20987.63")
    assert len(alerts) == 1 and "20987.63" in alerts[0]
    assert [e["event"] for e in events] == ["start_balance_recorded"]
    instance._requested_size(RULES)
    assert len(alerts) == 1  # told once, not on every trade


def test_automatic_start_balance_scales_lots_with_later_growth(tmp_path):
    store = StartBalanceStore(tmp_path / "start.json")
    _automatic_runner("1000", store)._requested_size(RULES)
    assert _automatic_runner("1500", store)._requested_size(RULES) == Decimal("0.15")
    assert _automatic_runner("500", store)._requested_size(RULES) == Decimal("0.10")


def test_automatic_start_balance_survives_a_restart(tmp_path):
    path = tmp_path / "start.json"
    _automatic_runner("1000", StartBalanceStore(path))._requested_size(RULES)
    reopened = _automatic_runner("2000", StartBalanceStore(path))
    assert reopened._requested_size(RULES) == Decimal("0.20")


def test_saved_account_baseline_wins_over_default_new_account_value(tmp_path):
    path = tmp_path / "start.json"
    store = StartBalanceStore(path)
    store.record_if_missing(Decimal("20000"))
    instance = TaiDemoRunner(
        settings=TaiDemoSettings("demo", "paper", False, True),
        order_manager=Manager(Gateway()),
        position_gateway=Gateway(),
        signal_provider=lambda _bar: None,
        order_factory=lambda *_: None,
        control=Control(),
        balance_provider=lambda: Decimal("21000"),
        start_balance_store=store,
    )
    assert instance._requested_size(RULES) == Decimal("0.10")


def test_break_even_stop_stays_strictly_beyond_buy_position_level():
    gateway = Gateway()
    instance, _ = runner(
        gateway,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="100.9", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")
    assert gateway.modified[-1] == ("deal-1", Decimal("99.9"), Decimal("103"))


def test_real_runner_wires_stop_and_close_activity_to_order_manager():
    gateway = Gateway()
    instance, manager = runner(
        gateway,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="100.9", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]

    instance._move_stop_to_entry(gateway.positions[0], state, "cycle-stop")
    assert manager.broker_activity_calls == 2

    assert instance._close_for_new_signal("NSXUSD", "cycle-close", "TradingView")
    assert manager.broker_activity_calls == 4


def test_break_even_stop_moves_to_a_tighter_broker_safe_level_before_entry():
    gateway = Gateway()
    alerts: list[str] = []
    journal: list[dict] = []
    quotes = iter(
        (
            _spread_rules(bid="100.9", ask="100.9", tick="0.1"),
            _spread_rules(bid="100.4", ask="100.4", tick="0.1"),
            _spread_rules(bid="101.0", ask="101.0", tick="0.1"),
        )
    )
    instance, _ = runner(
        gateway,
        alerts=alerts,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: next(quotes),
    )
    instance.on_bar(bar())
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified[-1] == ("deal-1", Decimal("99.3"), Decimal("103"))
    assert not state.entry_stop_moved
    partial = [event for event in journal if event.get("event") == "stop_to_entry_partial"]
    assert partial and partial[0]["level"] == "99.3"
    assert any("MOVED CLOSER TO ENTRY" in alert for alert in alerts)

    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")
    assert gateway.modified[-1] == ("deal-1", Decimal("99.9"), Decimal("103"))
    assert state.entry_stop_moved


def test_market_distance_stop_rounds_away_from_reference_for_buy_and_sell():
    assert TaiDemoRunner._market_distance_stop(
        Direction.BUY, Decimal("100.4"), Decimal("1"), Decimal("0.1")
    ) == Decimal("99.3")
    assert TaiDemoRunner._market_distance_stop(
        Direction.SELL, Decimal("99.6"), Decimal("1"), Decimal("0.1")
    ) == Decimal("100.7")


def test_break_even_stop_moves_to_a_broker_safe_level_for_sell():
    gateway = Gateway()
    journal: list[dict] = []
    quotes = iter(
        (
            _spread_rules(bid="99.0", ask="99.1", tick="0.1"),
            _spread_rules(bid="99.0", ask="100.1", tick="0.1"),
        )
    )
    instance, _ = runner(
        gateway,
        direction=Direction.SELL,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: next(quotes),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    gateway.positions[0] = Position(
        "deal-1",
        "NSXUSD",
        Direction.SELL,
        Decimal("3"),
        Decimal("100"),
        Decimal("101.5"),
        Decimal("97"),
    )
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified[-1] == ("deal-1", Decimal("101.2"), Decimal("97"))
    assert not state.entry_stop_moved
    assert any(event.get("event") == "stop_to_entry_partial" for event in journal)


def test_break_even_fallback_never_loosens_an_existing_protective_stop():
    gateway = Gateway()
    journal: list[dict] = []
    instance, _ = runner(
        gateway,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.4", ask="100.4", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    gateway.positions[0] = Position(
        "deal-1",
        "NSXUSD",
        Direction.BUY,
        Decimal("3"),
        Decimal("100"),
        Decimal("99.8"),
        Decimal("103"),
    )
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified == []
    deferred = [event for event in journal if event.get("event") == "stop_to_entry_deferred"]
    assert deferred and deferred[-1]["reason"] == "market_distance"


def test_break_even_exactly_at_quote_uses_the_market_distance_fallback():
    gateway = Gateway()
    instance, _ = runner(
        gateway,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="100", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    gateway.positions[0] = Position(
        "deal-1",
        "NSXUSD",
        Direction.BUY,
        Decimal("3"),
        Decimal("100"),
        Decimal("98.5"),
        Decimal("103"),
    )
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified[-1] == ("deal-1", Decimal("98.9"), Decimal("103"))
    assert not state.entry_stop_moved


def test_break_even_fallback_defers_when_price_retraces_through_entry():
    gateway = Gateway()
    journal: list[dict] = []
    instance, _ = runner(
        gateway,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="99.7", ask="99.7", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified == []
    assert any(
        event.get("event") == "stop_to_entry_deferred" and event.get("reason") == "market_distance"
        for event in journal
    )


def test_break_even_fallback_keeps_original_stop_when_quote_is_missing():
    gateway = Gateway()
    journal: list[dict] = []
    quotes = iter(
        (
            _spread_rules(bid="100.9", ask="100.9", tick="0.1"),
            _spread_rules(bid=None, ask=None, tick="0.1"),
        )
    )
    instance, _ = runner(
        gateway,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: next(quotes),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified == []
    assert any(event.get("reason") == "market_distance" for event in journal)


def test_break_even_partial_rejection_keeps_original_stop_and_no_partial_event():
    class RejectPartialGateway(Gateway):
        def modify_position(self, deal_id, *, stop_level, profit_level=None):
            if stop_level == Decimal("99.3"):
                raise ValueError("broker temporarily rejected stop")
            return super().modify_position(
                deal_id, stop_level=stop_level, profit_level=profit_level
            )

    gateway = RejectPartialGateway()
    journal: list[dict] = []
    quotes = iter(
        (
            _spread_rules(bid="100.9", ask="100.9", tick="0.1"),
            _spread_rules(bid="100.4", ask="100.4", tick="0.1"),
        )
    )
    instance, _ = runner(
        gateway,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: next(quotes),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    assert gateway.modified == []
    assert gateway.positions[0].stop_level == Decimal("99")
    assert not any(event.get("event") == "stop_to_entry_partial" for event in journal)


@pytest.mark.parametrize("leg_target", [None, 1])
def test_break_even_fallback_is_shared_by_single_and_three_leg_states(leg_target):
    gateway = Gateway()
    instance, _ = runner(
        gateway,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.4", ask="100.4", tick="0.1"),
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    state = instance._managed["deal-1"]
    state.leg_target = leg_target
    instance._move_stop_to_entry(gateway.positions[0], state, "cycle")

    expected_target = Decimal("101") if leg_target is not None else Decimal("103")
    assert gateway.modified[-1] == ("deal-1", Decimal("99.3"), expected_target)
    assert not state.entry_stop_moved


def test_an_explicit_start_balance_overrides_the_saved_one(tmp_path):
    store = StartBalanceStore(tmp_path / "start.json")
    store.record_if_missing(Decimal("1000"))
    assert _sizing_runner("1500", "1500")._requested_size(RULES) == Decimal("0.10")
    assert store.get() == Decimal("1000")


def test_no_start_balance_and_no_store_refuses_the_entry():
    with pytest.raises(TaiDemoRefused, match="no start balance"):
        _automatic_runner("1000", None)._requested_size(RULES)


def test_a_damaged_start_balance_file_refuses_instead_of_guessing(tmp_path):
    path = tmp_path / "start.json"
    path.write_text("garbage", encoding="utf-8")
    with pytest.raises(TaiDemoRefused, match="start balance unavailable"):
        _automatic_runner("1000", StartBalanceStore(path))._requested_size(RULES)
    assert path.read_text(encoding="utf-8") == "garbage"


def test_persisted_position_restores_management_and_prevents_duplicate_entry(tmp_path: Path):
    state_path = tmp_path / "state" / "tai.json"
    gateway = Gateway()
    first, _ = runner(gateway, state_path=state_path, epic="NSXUSD")
    assert first.on_bar(bar()).action == "SUBMITTED"
    restored, manager = runner(gateway, state_path=state_path, epic="NSXUSD")
    assert restored.on_bar(bar()).reason == "one_position_rule"
    assert manager.submits == []
    restored.on_bar(bar(high="103"))
    assert gateway.closed == ["deal-1"]


def test_missing_broker_position_is_dropped_and_journaled(tmp_path: Path):
    state_path = tmp_path / "tai.json"
    gateway = Gateway()
    first, _ = runner(gateway, state_path=state_path, epic="NSXUSD")
    assert first.on_bar(bar()).action == "SUBMITTED"
    gateway.positions.clear()
    events = []
    restored, manager = runner(gateway, state_path=state_path, epic="NSXUSD", journal=events.append)
    assert any(event["event"] == "reconcile_closed" for event in events)
    assert restored.on_bar(bar()).action == "SUBMITTED"
    assert len(manager.submits) == 1


def test_unknown_broker_position_refuses_entries_and_alerts(tmp_path: Path):
    gateway = Gateway()
    gateway.positions.append(
        Position(
            "unknown",
            "NSXUSD",
            Direction.BUY,
            Decimal("1"),
            Decimal("100"),
            Decimal("99"),
            Decimal("103"),
        )
    )
    alerts = []
    instance, manager = runner(
        gateway, state_path=tmp_path / "tai.json", epic="NSXUSD", alerts=alerts
    )
    assert instance.on_bar(bar()).reason == "one_position_rule"
    assert manager.submits == []
    assert any("unmanaged" in alert for alert in alerts)


def test_corrupt_state_fails_closed_without_entry(tmp_path: Path):
    state_path = tmp_path / "tai.json"
    state_path.write_text("not-json", encoding="utf-8")
    alerts = []
    instance, manager = runner(Gateway(), state_path=state_path, epic="NSXUSD", alerts=alerts)
    assert instance.on_bar(bar()).reason == "startup_reconciliation_failed"
    assert manager.submits == []
    assert any("corrupt" in alert for alert in alerts)


def test_transient_startup_reconciliation_failure_recovers_on_next_broker_read():
    class FlakyGateway(Gateway):
        def __init__(self):
            super().__init__()
            self.fail_once = True

        def get_positions(self):
            if self.fail_once:
                self.fail_once = False
                raise RuntimeError("temporary broker outage")
            return super().get_positions()

    gateway = FlakyGateway()
    instance, manager = runner(gateway)

    outcome = instance.on_bar(bar())

    assert outcome.action == "SUBMITTED"
    assert outcome.reason == "entry_submitted"
    assert len(manager.submits) == 1


def test_dry_run_shadow_survives_restart_without_gateway_calls(tmp_path: Path):
    class NoBrokerGateway(Gateway):
        def get_positions(self):
            raise AssertionError("dry-run must not call the broker")

    state_path = tmp_path / "tai.json"
    gateway = NoBrokerGateway()
    manager = Manager(gateway)
    settings = TaiDemoSettings("demo", "paper", False, True, dry_run=True)

    def make():
        return TaiDemoRunner(
            settings=settings,
            order_manager=manager,
            position_gateway=gateway,
            signal_provider=lambda _bar: TaiSignal(Direction.BUY, Decimal("100"), Decimal("99")),
            order_factory=lambda signal, cycle_id: OrderRequest(
                cycle_id,
                "NSXUSD",
                signal.direction,
                Decimal("3"),
                signal.entry,
                signal.stop,
                signal.levels()[2],
            ),
            control=Control(),
            state_path=state_path,
            epic="NSXUSD",
        )

    assert make().on_bar(bar()).action == "DRY_RUN"
    assert make().on_bar(bar()).reason == "one_position_rule"
    assert manager.submits == []


def test_dry_run_structure_stop_frees_next_entry_and_alerts_flat():
    signal = TaiSignal(Direction.BUY, Decimal("100"), Decimal("99"))
    signals = iter((signal, None, signal))
    alerts = []
    instance, manager = runner(
        Gateway(),
        signal_provider=lambda _bar: next(signals),
        alerts=alerts,
        dry_run=True,
    )
    assert instance.on_bar(bar()).action == "DRY_RUN"
    assert instance.on_bar(bar(low="98")).reason == "no_signal"
    assert instance.on_bar(bar()).action == "DRY_RUN"
    assert manager.submits == []
    assert any("flat" in alert and "stop" in alert for alert in alerts)


def test_dry_run_entry_stop_after_target_one_frees_next_entry_and_alerts_flat():
    signal = TaiSignal(Direction.BUY, Decimal("100"), Decimal("99"))
    signals = iter((signal, None, signal))
    alerts = []
    instance, _ = runner(
        Gateway(),
        signal_provider=lambda _bar: next(signals),
        alerts=alerts,
        dry_run=True,
    )
    assert instance.on_bar(bar()).action == "DRY_RUN"
    assert instance.on_bar(bar(price="100.5", high="101", low="100.5")).reason == (
        "one_position_rule"
    )
    assert instance.on_bar(bar(price="99.5", high="100", low="99.5")).reason == "no_signal"
    assert instance.on_bar(bar()).action == "DRY_RUN"
    assert any("flat" in alert and "stop_entry" in alert for alert in alerts)


def test_live_missing_position_is_dropped_and_later_signal_can_enter():
    signal = TaiSignal(Direction.BUY, Decimal("100"), Decimal("99"))
    signals = iter((signal, None, signal))
    gateway = Gateway()
    events = []
    alerts = []
    instance, manager = runner(
        gateway,
        signal_provider=lambda _bar: next(signals),
        journal=events.append,
        alerts=alerts,
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    gateway.positions.clear()
    assert instance.on_bar(bar()).reason == "no_signal"
    assert instance.on_bar(bar()).action == "SUBMITTED"
    assert len(manager.submits) == 2
    assert any(event["event"] == "reconcile_closed" for event in events)
    assert not any("CLOSED" in alert and "Capital.com" in alert for alert in alerts)


def test_broker_refusing_a_partial_exit_does_not_crash_the_bar_and_alerts_once():
    class RefusingGateway(Gateway):
        def close_partial(self, deal_id, size):
            raise RuntimeError("broker refused")

    gateway = RefusingGateway()
    alerts: list[str] = []
    journal: list[dict] = []
    instance, _ = runner(gateway, alerts=alerts, journal=journal.append)
    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))  # target 1: refused partial, bar must still complete
    instance.on_bar(bar(high="102"))
    assert gateway.partial == []
    assert not any(e["event"] == "scale_out_failed" for e in journal)
    assert any("single-leg mode" in message for message in alerts)


def test_partial_exit_retries_after_failure_and_reports_success():
    class FlakyPartialGateway(Gateway):
        failures = 1

        def close_partial(self, deal_id, size):
            if self.failures:
                self.failures -= 1
                raise RuntimeError("broker busy")
            return super().close_partial(deal_id, size)

    gateway = FlakyPartialGateway()
    alerts: list[str] = []
    instance, _ = runner(gateway, alerts=alerts)
    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))
    assert gateway.partial == []
    instance.on_bar(bar(high="101"))
    assert gateway.partial == []
    assert sum("single-leg mode" in alert for alert in alerts) == 1


def test_single_leg_mode_never_sends_an_opposite_partial_order():
    gateway = Gateway()
    alerts: list[str] = []
    instance, _ = runner(gateway, alerts=alerts)
    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))
    assert gateway.partial == []
    assert any("single-leg mode" in alert for alert in alerts)


def test_stop_to_entry_is_retried_on_later_bars_after_a_broker_refusal():
    class FlakyGateway(Gateway):
        failures = 1

        def modify_position(self, deal_id, *, stop_level, profit_level=None):
            if self.failures:
                self.failures -= 1
                raise ValueError("too close to market")
            return super().modify_position(
                deal_id, stop_level=stop_level, profit_level=profit_level
            )

    gateway = FlakyGateway()
    journal: list[dict] = []
    instance, _ = runner(gateway, journal=journal.append)
    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))  # target 1 hit, break-even refused
    assert gateway.modified == []
    instance.on_bar(bar())  # next bar retries without needing the target again
    assert gateway.modified == [("deal-1", Decimal("99.9"), Decimal("103"))]
    retries = [event for event in journal if event.get("event") == "stop_to_entry_retry"]
    assert len(retries) == 1
    assert retries[0]["deal_id"] == "deal-1"
    assert retries[0]["leg_target"] is None
    assert retries[0]["retry_attempt"] == 2
    assert retries[0]["requested_stop"] == "100"
    assert retries[0]["trigger"] == "next_closed_bar"


def test_position_level_stop_rejection_is_deferred_and_alerted_once():
    class PositionLevelGateway(Gateway):
        failures = 1

        def modify_position(self, deal_id, *, stop_level, profit_level=None):
            if self.failures:
                self.failures -= 1
                raise ValueError("BUY stop must remain below the position level")
            return super().modify_position(
                deal_id, stop_level=stop_level, profit_level=profit_level
            )

    gateway = PositionLevelGateway()
    alerts: list[str] = []
    journal: list[dict] = []
    instance, _ = runner(gateway, alerts=alerts, journal=journal.append)

    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))  # TP1 hit; broker rejects the first move
    instance.on_bar(bar())  # retry succeeds without another failure alert

    deferred = [event for event in journal if event.get("event") == "stop_to_entry_deferred"]
    assert deferred and deferred[0]["reason"] == "position_level"
    assert not any(event.get("event") == "stop_to_entry_failed" for event in journal)
    assert sum("STOP NOT MOVED TO ENTRY" in alert for alert in alerts) == 1
    assert any("STOP MOVED TO ENTRY" in alert for alert in alerts)
    assert gateway.modified == [("deal-1", Decimal("99.9"), Decimal("103"))]


def test_missing_tick_uses_a_strict_side_buffer_against_the_adapter_guard():
    class PositionLevelGuard(Gateway):
        def modify_position(self, deal_id, *, stop_level, profit_level=None):
            position = next(item for item in self.positions if item.deal_id == deal_id)
            if stop_level >= position.level:
                raise ValueError("BUY stop must remain below the position level")
            return super().modify_position(
                deal_id, stop_level=stop_level, profit_level=profit_level
            )

    gateway = PositionLevelGuard()
    journal: list[dict] = []
    instance, _ = runner(gateway, journal=journal.append)

    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))

    assert gateway.modified == [("deal-1", Decimal("99.9"), Decimal("103"))]
    assert not any(event.get("event") == "stop_to_entry_failed" for event in journal)


def test_break_even_stop_never_sits_on_the_wrong_side_of_the_fill():
    gateway = Gateway()
    instance, manager = runner(gateway)
    instance.on_bar(bar())
    # the fill came in better than the signal entry (BUY filled below 100)
    gateway.positions[0] = Position(
        "deal-1",
        "NSXUSD",
        Direction.BUY,
        Decimal("3"),
        Decimal("99.5"),
        Decimal("99"),
        Decimal("103"),
    )
    instance.on_bar(bar(high="101"))
    assert gateway.modified[0][1] == Decimal("99.4")


def test_break_even_stop_uses_one_tick_buffer_for_broker_rules():
    gateway = Gateway()
    instance, _ = runner(
        gateway,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101.1", tick="0.1"),
    )
    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))
    assert gateway.modified[0][1] == Decimal("99.9")


def test_break_even_stop_is_deferred_when_live_market_is_too_close():
    gateway = Gateway()
    alerts = []
    journal = []
    instance, _ = runner(
        gateway,
        alerts=alerts,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="99.5", ask="99.7", tick="0.1"),
    )

    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))

    assert gateway.modified == []
    deferred = [event for event in journal if event.get("event") == "stop_to_entry_deferred"]
    assert deferred and deferred[0]["reason"] == "market_distance"
    assert len(alerts) == 3
    assert any("STOP NOT MOVED TO ENTRY" in alert for alert in alerts)


def test_break_even_stop_retries_after_market_distance_becomes_valid():
    gateway = Gateway()
    quotes = iter(
        (
            _spread_rules(bid="99.5", ask="99.7", tick="0.1"),
            _spread_rules(bid="101.0", ask="101.2", tick="0.1"),
        )
    )
    instance, _ = runner(
        gateway,
        instrument_rules_provider=lambda _epic: next(quotes),
    )

    instance.on_bar(bar())
    instance.on_bar(bar(high="101"))
    instance.on_bar(bar())

    assert gateway.modified == [("deal-1", Decimal("99.9"), Decimal("103"))]


class _ExternalSignals:
    """Signal source that only knows how to build an entry for an outside decision."""

    def __call__(self, _bar):
        return TaiSignal(Direction.BUY, Decimal("100"), Decimal("99"))

    def external_signal(self, direction, rules):
        entry = rules.ask if direction is Direction.BUY else rules.bid
        stop = entry - Decimal("10") if direction is Direction.BUY else entry + Decimal("10")
        return TaiSignal(direction, entry, stop)


class _RetainedExternalSignals(_ExternalSignals):
    def retention_snapshot(self):
        return {
            "signal_bar": {
                "at": "2026-12-15T14:33:00+00:00",
                "epic": "NSXUSD",
                "open": "100",
                "high": "101",
                "low": "99",
                "close": "100.5",
                "timeframe_minutes": 3,
                "closed": True,
            },
            "indicators": {"atr": "1.25", "ema": "98.5", "adx": "24.0"},
        }


def _external_runner(gateway, **kwargs):
    signal_provider = kwargs.pop("signal_provider", _ExternalSignals())
    return runner(
        gateway,
        signal_provider=signal_provider,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="100.5"),
        epic="NSXUSD",
        **kwargs,
    )


def test_external_signal_enters_through_the_order_manager() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    outcome = tai.on_external_signal(Direction.BUY)
    assert (outcome.action, outcome.reason) == ("SUBMITTED", "entry_submitted")
    cycle_id, order = manager.submits[0]
    assert cycle_id.startswith("tai-tv-")
    assert order.direction is Direction.BUY and order.reference_price == Decimal("100.5")
    assert order.stop_level == Decimal("90.5")


def test_trade_retention_joins_entry_and_lifecycle_events() -> None:
    journal: list[dict] = []
    gateway = Gateway()
    tai, _manager = _external_runner(
        gateway,
        signal_provider=_RetainedExternalSignals(),
        journal=journal.append,
    )

    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    tai.on_bar(bar(high="111"))

    entry = next(event for event in journal if event.get("event") == "entry")
    retained = entry["trade_retention"]
    assert retained["trade"]["cycle_id"].startswith("tai-tv-")
    assert retained["trade"]["plan"]["targets"]
    assert retained["signal_bar"]["close"] == "100.5"
    assert retained["indicators"]["atr"] == "1.25"
    reached = next(event for event in journal if event.get("event") == "single_leg_target_reached")
    assert reached["trade_retention"] == retained


def test_trade_retention_candle_path_excludes_pre_signal_bars() -> None:
    gateway = Gateway()
    tai, _manager = _external_runner(
        gateway,
        signal_provider=_RetainedExternalSignals(),
    )
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    state = next(iter(tai._managed.values()))
    before = ClosedBar(
        datetime(2026, 12, 15, 14, 30, tzinfo=UTC),
        "NSXUSD",
        Decimal("99"),
        Decimal("100"),
        Decimal("98"),
        Decimal("99.5"),
        closed=True,
    )
    after = ClosedBar(
        datetime(2026, 12, 15, 14, 36, tzinfo=UTC),
        "NSXUSD",
        Decimal("100"),
        Decimal("101"),
        Decimal("99"),
        Decimal("100.5"),
        closed=True,
    )
    tai._record_retention_bar(before)
    assert state.retention["candle_path"] == []
    tai._record_retention_bar(after)
    assert [item["at"] for item in state.retention["candle_path"]] == ["2026-12-15T14:36:00+00:00"]


def test_external_signal_reuses_rules_used_to_build_the_signal() -> None:
    gateway = Gateway()
    calls: list[bool] = []

    def rules_provider(_epic):
        calls.append(True)
        return _spread_rules(bid="100", ask="100.5")

    tai, _manager = runner(
        gateway,
        signal_provider=_ExternalSignals(),
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=rules_provider,
        epic="NSXUSD",
    )

    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    assert len(calls) == 1


def test_external_signal_replaces_the_open_trade_and_respects_kill_and_pause() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    again = tai.on_external_signal(Direction.SELL)
    assert (again.action, again.reason) == ("SUBMITTED", "entry_submitted")
    assert gateway.closed == ["deal-1"] and len(manager.submits) == 2
    # Startup reconciliation reads positions once; each external signal then
    # reuses its single snapshot instead of issuing duplicate reads within the
    # signal path.
    assert gateway.get_positions_calls == 4
    assert manager.submits[1][1].direction is Direction.SELL


def test_repeated_same_direction_external_signal_does_not_replace_open_trade() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    repeated = tai.on_external_signal(Direction.BUY)
    assert (repeated.action, repeated.reason) == ("NO_TRADE", "duplicate_open_signal")
    assert gateway.closed == []
    assert len(manager.submits) == 1

    paused, paused_manager = _external_runner(Gateway(), control=Control(ControlMode.PAUSE))
    assert paused.on_external_signal(Direction.BUY).reason == "execution_paused"
    assert paused_manager.submits == []

    killed_gateway = Gateway()
    killed, killed_manager = _external_runner(killed_gateway, control=Control(ControlMode.KILL))
    assert killed.on_external_signal(Direction.BUY).reason == "kill_switch_active"
    assert killed_manager.submits == []


@pytest.mark.parametrize(
    ("mode", "reason", "why"),
    (
        (ControlMode.PAUSE, "execution_paused", "This account is paused."),
        (ControlMode.KILL, "kill_switch_active", "The kill switch is on"),
    ),
)
def test_blocked_external_signal_is_recorded_and_reminds_once(mode, reason, why) -> None:
    events: list[dict] = []
    alerts: list[str] = []
    tai, manager = _external_runner(
        Gateway(), control=Control(mode), journal=events.append, alerts=alerts
    )

    first = tai.on_external_signal(Direction.BUY)
    second = tai.on_external_signal(Direction.SELL)

    assert (first.action, first.reason) == ("NO_TRADE", reason)
    assert (second.action, second.reason) == ("NO_TRADE", reason)
    assert manager.submits == []
    blocked = [e for e in events if e["event"] == "external_signal_blocked"]
    assert [(e["direction"], e["reason"], e["epic"]) for e in blocked] == [
        ("BUY", reason, "NSXUSD"),
        ("SELL", reason, "NSXUSD"),
    ]
    assert not [e for e in events if e["event"] == "external_signal"]
    reminders = [message for message in alerts if "NOT TRADED" in message]
    assert len(reminders) == 1
    assert "NOT TRADED NSXUSD BUY" in reminders[0] and why in reminders[0]


def test_blocked_signal_reminder_repeats_after_the_window_and_after_a_resume(monkeypatch) -> None:
    clock = [1000.0]
    monkeypatch.setattr("trader.experiments.tai_demo.time.monotonic", lambda: clock[0])
    alerts: list[str] = []
    control = Control(ControlMode.PAUSE)
    tai, _manager = _external_runner(Gateway(), control=control, alerts=alerts)

    def reminders() -> int:
        return sum("This account is paused." in message for message in alerts)

    tai.on_external_signal(Direction.BUY)
    clock[0] += 6 * 60 * 60 - 1
    tai.on_external_signal(Direction.BUY)
    assert reminders() == 1
    clock[0] += 1
    tai.on_external_signal(Direction.BUY)
    assert reminders() == 2

    control.mode = ControlMode.RUN
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    control.mode = ControlMode.PAUSE
    tai.on_external_signal(Direction.SELL)
    assert reminders() == 3


def test_blocked_signal_reporting_failure_never_changes_the_outcome() -> None:
    def broken(_value) -> None:
        raise RuntimeError("storage or telegram is down")

    tai, manager = _external_runner(Gateway(), control=Control(ControlMode.PAUSE))
    tai._journal = broken
    tai._alert = broken

    outcome = tai.on_external_signal(Direction.BUY)

    assert (outcome.action, outcome.reason) == ("NO_TRADE", "execution_paused")
    assert manager.submits == []


def test_external_signal_ignores_a_wrong_market_closed_flag_and_the_spread_guard() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    tai.on_bar(bar(market_open=False, in_break=True))
    outcome = tai.on_external_signal(Direction.SELL)
    assert (outcome.action, outcome.reason) == ("SUBMITTED", "entry_submitted")
    assert len(manager.submits) == 1


def test_external_signal_uses_the_relaxed_guardian_path_when_available() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    relaxed = []
    manager.submit_relaxed = lambda cycle_id, order: (
        relaxed.append(order) or manager.submit(cycle_id, order)
    )
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    assert len(relaxed) == 1


def test_tradingview_mode_never_opens_an_entry_from_the_local_signal() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    tai.external_signals_only = True
    outcome = tai.on_bar(bar())
    assert (outcome.action, outcome.reason) == ("NO_TRADE", "awaiting_tradingview_alert")
    assert manager.submits == []


def test_tradingview_mode_updates_state_without_running_local_signal_features() -> None:
    class Provider(_ExternalSignals):
        def __init__(self) -> None:
            self.calls = 0
            self.update_calls = 0

        def __call__(self, _bar):
            self.calls += 1
            return super().__call__(_bar)

        def update_only(self, _bar):
            self.update_calls += 1

    provider = Provider()
    tai, _manager = _external_runner(Gateway(), signal_provider=provider)
    tai.external_signals_only = True

    assert tai.on_bar(bar()).reason == "awaiting_tradingview_alert"
    assert provider.calls == 0
    assert provider.update_calls == 1


def test_external_signal_that_cannot_be_built_is_refused_not_traded() -> None:
    gateway = Gateway()
    alerts = []

    class Broken(_ExternalSignals):
        def external_signal(self, direction, rules):
            raise ValueError("ATR is not ready for an external signal")

    tai, manager = runner(
        gateway,
        signal_provider=Broken(),
        alerts=alerts,
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="100.5"),
        epic="NSXUSD",
    )
    outcome = tai.on_external_signal(Direction.BUY)
    assert (outcome.action, outcome.reason) == ("REJECTED", "external_signal_unusable")
    assert manager.submits == [] and alerts


def test_entry_alert_text_carries_the_full_plan() -> None:
    from decimal import Decimal

    from trader.experiments.tai_demo import Direction, TaiDemoRunner, TaiSignal

    signal = TaiSignal(
        direction=Direction.SELL,
        entry=Decimal("26540.0"),
        stop=Decimal("26542.6"),
        targets=(Decimal("26537.4"), Decimal("26534.8"), Decimal("26532.2")),
    )
    text = TaiDemoRunner._entry_text(
        object.__new__(TaiDemoRunner),
        "US100",
        signal,
        Decimal("0.11"),
        Decimal("26540.1"),
        Decimal("2.86"),
    )
    for part in (
        "ENTRY SELL US100",
        "Size: 0.11",
        "Entry: 26540.1",
        "SL: 26542.6",
        "1R = $2.86",
        "TP1: 26537.4",
        "TP2: 26534.8",
        "TP3: 26532.2",
    ):
        assert part in text


def test_check_broker_closed_notices_a_closed_trade_without_a_bar():
    signal = TaiSignal(Direction.BUY, Decimal("100"), Decimal("99"))
    gateway = Gateway()
    events = []
    alerts = []
    instance, _manager = runner(
        gateway,
        signal_provider=lambda _bar: signal,
        journal=events.append,
        alerts=alerts,
    )
    assert instance.on_bar(bar()).action == "SUBMITTED"
    instance.check_broker_closed()  # still open: nothing happens
    assert not any(event["event"] == "reconcile_closed" for event in events)
    gateway.positions.clear()
    instance.check_broker_closed()
    assert any(event["event"] == "reconcile_closed" for event in events)
    assert not any("CLOSED" in alert for alert in alerts)
    assert any(event["event"] == "close_detected_pending_result" for event in events)
    instance.check_broker_closed()  # nothing tracked any more: quiet
    assert sum(event["event"] == "reconcile_closed" for event in events) == 1


def test_check_broker_closed_aggregates_three_legs_into_one_alert():
    gateway = Gateway()
    alerts: list[str] = []
    legs = []
    managed = {}
    for index, size in enumerate((Decimal("1.2"), Decimal("0.9"), Decimal("0.9")), start=1):
        deal_id = f"deal-{index}"
        legs.append(
            Position(
                deal_id,
                "NSXUSD",
                Direction.BUY,
                size,
                Decimal("100"),
                Decimal("99"),
                Decimal("103"),
            )
        )
        managed[deal_id] = _ManagedPosition(
            epic="NSXUSD",
            entry=Decimal("100"),
            risk=Decimal("1"),
            direction=Direction.BUY,
            targets=(Decimal("101"), Decimal("102"), Decimal("103")),
            original_size=size,
            leg_target=index,
            retention={"trade": {"cycle_id": "entry-cycle"}},
        )
    gateway.positions.extend(legs)
    instance, _manager = runner(gateway, alerts=alerts, managed_state=managed)
    gateway.positions.clear()
    instance.check_broker_closed()
    closed = [alert for alert in alerts if "CLOSED NSXUSD" in alert]
    assert closed == []


def test_external_signal_passes_the_tradingview_reference_to_the_builder() -> None:
    seen = []

    class Builder(_ExternalSignals):
        def external_signal(self, direction, rules, reference=None):
            seen.append(reference)
            return super().external_signal(direction, rules)

    gateway = Gateway()
    instance, _manager = runner(
        gateway,
        signal_provider=Builder(),
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="100.5"),
        epic="NSXUSD",
    )
    instance.on_external_signal(Direction.BUY, reference_price=Decimal("101"))
    assert seen == [Decimal("101")]


def test_a_refusal_by_the_broker_is_not_reported_as_a_guardian_veto():
    events = []
    alerts = []
    tai, manager = runner(Gateway(), journal=events.append, alerts=alerts)
    manager.raises = ExecutionPaused(
        "the broker refused the order: error.invalid.stoploss.minvalue: 3902.97"
    )
    result = tai.on_bar(bar())
    assert result.reason == "broker_refused"
    assert any(event["event"] == "broker_refused" for event in events)
    assert not any(event["event"] == "guardian_veto" for event in events)
    assert any("Capital.com refused" in alert and "3902.97" in alert for alert in alerts)


class _RefusesOnce(Manager):
    """Refuses the first order the way Capital.com refuses a too-close stop."""

    def __init__(self, gateway, message):
        super().__init__(gateway)
        self._message = message

    def submit(self, cycle_id, order):
        if not self.submits:
            self.submits.append((cycle_id, order))
            raise ExecutionPaused(self._message)
        return super().submit(cycle_id, order)


class _ThreeLegRefusesThenFills(Manager):
    def __init__(self, gateway, message, failures):
        super().__init__(gateway)
        self.message = message
        self.failures = failures
        self.batch_calls = []
        self.paused = False

    def submit_legs(
        self,
        cycle_id,
        orders,
        *,
        total_size,
        target_levels,
        size_step=None,
        relaxed=False,
    ):
        del total_size, target_levels, size_step, relaxed
        self.batch_calls.append((cycle_id, tuple(orders)))
        if len(self.batch_calls) <= self.failures:
            raise ExecutionPaused(self.message)
        receipts = []
        for index, order in enumerate(orders, start=1):
            deal_id = f"deal-{len(self.submits) + index}"
            position = Position(
                deal_id,
                order.epic,
                order.direction,
                order.size,
                order.reference_price,
                order.stop_level,
                order.profit_level,
            )
            self.gateway.positions.append(position)
            receipts.append(OrderReceipt(cycle_id, f"ref-{deal_id}", deal_id, position))
        return tuple(receipts)


def _external_with_refusal(message, direction):
    gateway = Gateway()
    events: list[dict] = []
    tai, manager = _external_runner(gateway, journal=events.append)
    refusing = _RefusesOnce(gateway, message)
    tai._orders = refusing
    return tai, refusing, events, tai.on_external_signal(direction)


def test_a_too_close_stop_is_retried_once_at_the_stop_the_broker_asked_for() -> None:
    tai, manager, events, outcome = _external_with_refusal(
        "the broker refused the order: error.invalid.stoploss.minvalue: 112.4", Direction.SELL
    )
    assert (outcome.action, outcome.reason) == ("SUBMITTED", "entry_submitted")
    assert len(manager.submits) == 2
    first, second = manager.submits[0][1], manager.submits[1][1]
    assert first.stop_level == Decimal("110")
    assert second.stop_level == Decimal("114")  # 112.4 + one tick, on a tick
    assert manager.submits[1][0].endswith("-retry")
    assert any(event["event"] == "order_retry" for event in events)


def test_a_buy_is_retried_from_the_maxvalue_the_broker_names() -> None:
    _tai, manager, events, outcome = _external_with_refusal(
        "the broker refused the order: error.invalid.stoploss.maxvalue: 87.6", Direction.BUY
    )
    assert outcome.action == "SUBMITTED" and len(manager.submits) == 2
    assert manager.submits[1][1].stop_level == Decimal("86")  # 87.6 - one tick, floored
    assert manager.submits[1][1].size == manager.submits[0][1].size
    retry = next(event for event in events if event["event"] == "order_retry")
    assert retry["stop_clamped_from"] == Decimal("90.5")
    assert retry["stop_clamped_to"] == Decimal("86")


def test_buy_stop_retry_uses_a_newer_stricter_broker_limit() -> None:
    gateway = Gateway()
    rules_calls = 0

    def rules_provider(_epic):
        nonlocal rules_calls
        rules_calls += 1
        # The second quote is lower, so Capital.com's max acceptable BUY stop
        # is stricter than the stale limit in the first refusal.
        bid = "100" if rules_calls == 1 else "89.5"
        return _spread_rules(bid=bid, ask="100.5" if rules_calls == 1 else "90")

    tai, _manager = runner(
        gateway,
        signal_provider=_ExternalSignals(),
        balance_provider=lambda: Decimal("1000"),
        instrument_rules_provider=rules_provider,
        epic="NSXUSD",
    )
    manager = _RefusesOnce(
        gateway,
        "the broker refused the order: error.invalid.stoploss.maxvalue: 89.6",
    )
    tai._orders = manager

    outcome = tai.on_external_signal(Direction.BUY)

    assert outcome.action == "SUBMITTED"
    assert rules_calls == 2
    assert manager.submits[1][1].stop_level == Decimal("86")


@pytest.mark.parametrize("failures", (1, 2))
def test_three_leg_broker_minimum_retry_is_one_bounded_guardian_attempt(
    failures,
) -> None:
    gateway = Gateway()
    journal = []
    tai, _manager = runner(
        gateway,
        three_legs=True,
        signal_provider=_ExternalSignals(),
        balance_provider=lambda: Decimal("30000"),
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100", ask="100.5"),
        epic="NSXUSD",
        journal=journal.append,
    )
    manager = _ThreeLegRefusesThenFills(
        gateway,
        "the broker refused the order: error.invalid.stoploss.maxvalue: 87.6",
        failures,
    )
    tai._orders = manager

    outcome = tai.on_external_signal(Direction.BUY)

    assert len(manager.batch_calls) == 2
    assert manager.batch_calls[1][0].endswith("-retry")
    assert all(len(order.client_order_id) <= 36 for order in manager.batch_calls[1][1])
    assert not manager.paused
    if failures == 1:
        assert outcome.action == "SUBMITTED"
        assert len(gateway.positions) == 3
    else:
        assert (outcome.action, outcome.reason) == ("REJECTED", "broker_refused")
        assert gateway.positions == []


def test_a_stop_that_would_more_than_double_the_risk_is_not_retried() -> None:
    _tai, manager, events, outcome = _external_with_refusal(
        "the broker refused the order: error.invalid.stoploss.minvalue: 125", Direction.SELL
    )
    assert (outcome.action, outcome.reason) == ("REJECTED", "broker_refused")
    assert len(manager.submits) == 1
    assert not any(event["event"] == "order_retry" for event in events)
    refusal = next(event for event in events if event["event"] == "broker_refused")
    assert "more than double" in refusal["reason"]


def test_the_retry_happens_only_once() -> None:
    gateway = Gateway()
    tai, manager = _external_runner(gateway)
    manager.raises = ExecutionPaused(
        "the broker refused the order: error.invalid.stoploss.minvalue: 112.4"
    )
    outcome = tai.on_external_signal(Direction.SELL)
    assert outcome.reason == "broker_refused"
    assert len(manager.submits) == 2


def _three_leg_setup(direction=Direction.BUY):
    gateway = Gateway()
    legs, managed = [], {}
    for index, size in enumerate((Decimal("1.2"), Decimal("0.9"), Decimal("0.9")), start=1):
        deal_id = f"deal-{index}"
        legs.append(
            Position(
                deal_id,
                "NSXUSD",
                direction,
                size,
                Decimal("100"),
                Decimal("99"),
                Decimal("103"),
            )
        )
        managed[deal_id] = _ManagedPosition(
            epic="NSXUSD",
            entry=Decimal("100"),
            risk=Decimal("1"),
            direction=direction,
            targets=(Decimal("101"), Decimal("102"), Decimal("103")),
            original_size=size,
            leg_target=index,
            retention={"trade": {"cycle_id": "entry-cycle"}},
        )
    gateway.positions.extend(legs)
    return gateway, managed


def test_broker_take_profit_on_leg_one_moves_the_other_legs_stops_to_entry():
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: [
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"}
        ],
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    moved = {deal for deal, _stop, _limit in gateway.modified}
    assert moved == {"deal-2", "deal-3"}
    assert all(stop >= Decimal("99.9") for _deal, stop, _limit in gateway.modified)
    assert 1 in instance._managed["deal-2"].hit and 1 in instance._managed["deal-3"].hit


@pytest.mark.parametrize(
    "rows",
    (
        (
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "USER", "type": "POSITION"},
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"},
        ),
        (
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"},
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "USER", "type": "POSITION"},
        ),
    ),
)
def test_close_reason_scans_all_real_shape_rows_regardless_of_order(rows):
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: rows,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert {deal for deal, _stop, _limit in gateway.modified} == {"deal-2", "deal-3"}


def test_opening_user_row_waits_for_tp_on_later_poll():
    gateway, managed = _three_leg_setup()
    calls = []

    def activity(_start, _end):
        calls.append(1)
        return (
            [{"epic": "NSXUSD", "dealId": "deal-1", "source": "USER", "type": "POSITION"}]
            if len(calls) == 1
            else [
                {"epic": "NSXUSD", "dealId": "deal-1", "source": "USER", "type": "POSITION"},
                {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"},
            ]
        )

    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=activity,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    instance._close_activity_queried_at = None
    instance.check_broker_closed()
    assert {deal for deal, _stop, _limit in gateway.modified} == {"deal-2", "deal-3"}


def test_broker_stop_out_without_leg_one_does_not_touch_other_legs():
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(gateway, managed_state=managed)
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-2"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert 1 not in instance._managed["deal-3"].hit


def test_unknown_leg_one_close_waits_without_moving_siblings_or_allowing_new_entry():
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: [],
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert instance._managed["deal-1"].broker_closed_pending
    assert "deal-1" in instance._managed


def test_manual_leg_one_close_does_not_move_siblings():
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: [
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "USER", "type": "POSITION"}
        ],
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert instance._managed["deal-1"].broker_closed_pending


@pytest.mark.parametrize(
    ("source", "pending"),
    (("SL", False), ("USER", True), ("CLOSE_OUT", False), ("DEALER", True), ("SYSTEM", True)),
)
def test_real_shape_non_tp_close_sources_do_not_move_siblings(source, pending):
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: [
            {"epic": "NSXUSD", "dealId": "deal-1", "source": source, "type": "POSITION"}
        ],
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert ("deal-1" in instance._managed) is pending


def test_activity_failure_is_pending_and_does_not_move_siblings():
    gateway, managed = _three_leg_setup()

    def broken(_start, _end):
        raise RuntimeError("history unavailable")

    instance, _manager = runner(gateway, managed_state=managed, activity_provider=broken)
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert instance._managed["deal-1"].broker_close_attempts == 1


def test_unknown_close_expires_after_bound_and_allows_next_entry():
    gateway, managed = _three_leg_setup()
    calls = []
    alerts = []

    def unknown(_start, _end):
        calls.append(1)
        return []

    instance, _manager = runner(
        gateway,
        managed_state={"deal-1": managed["deal-1"]},
        activity_provider=unknown,
        alerts=alerts,
    )
    gateway.positions.clear()
    base = datetime.now(UTC)
    instance._reconcile_closed("NSXUSD", tuple(), "cycle-1", base)
    instance._close_activity_queried_at = None
    instance._reconcile_closed("NSXUSD", tuple(), "cycle-2", base + timedelta(seconds=121))
    assert calls == [1, 1]
    assert instance._managed == {}
    assert any("close reason unavailable" in alert for alert in alerts)
    instance._startup_blocked = False
    assert instance.on_bar(bar()).action == "SUBMITTED"


def test_persisted_pending_leg_can_be_resolved_after_restart(tmp_path):
    gateway, managed = _three_leg_setup()
    managed["deal-1"].broker_closed_pending = True
    managed["deal-1"].broker_closed_at = datetime.now(UTC) - timedelta(seconds=5)
    managed["deal-1"].broker_close_attempts = 1
    state_path = tmp_path / "tai-state.json"
    first, _manager = runner(gateway, managed_state=managed, state_path=state_path)
    first._persist_state()
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    restored, _manager = runner(
        gateway,
        state_path=state_path,
        activity_provider=lambda _start, _end: [
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"}
        ],
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    restored.check_broker_closed()
    assert {deal for deal, _stop, _limit in gateway.modified} == {"deal-2", "deal-3"}


def test_missing_activity_provider_never_moves_siblings():
    gateway, managed = _three_leg_setup()
    instance, _manager = runner(gateway, managed_state=managed)
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert gateway.modified == []
    assert instance._managed["deal-1"].broker_closed_pending


def test_tp1_only_moves_siblings_from_the_same_entry_cycle():
    gateway, managed = _three_leg_setup()
    managed["deal-3"].retention = {"trade": {"cycle_id": "other-cycle"}}
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        activity_provider=lambda _start, _end: [
            {"epic": "NSXUSD", "dealId": "deal-1", "source": "TP", "type": "POSITION"}
        ],
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    gateway.positions[:] = [p for p in gateway.positions if p.deal_id != "deal-1"]
    instance.check_broker_closed()
    assert {deal for deal, _stop, _limit in gateway.modified} == {"deal-2"}


def test_deferred_break_even_is_retried_on_a_later_bar_for_leg_targets():
    gateway, managed = _three_leg_setup()
    managed["deal-2"].hit.add(1)
    managed["deal-2"].entry_stop_attempts = 1
    journal: list[dict] = []
    instance, _manager = runner(
        gateway,
        managed_state=managed,
        journal=journal.append,
        instrument_rules_provider=lambda _epic: _spread_rules(bid="100.9", ask="101", tick="0.1"),
    )
    instance._manage_exits(bar(), "cycle-retry")
    assert any(deal == "deal-2" for deal, _stop, _limit in gateway.modified)
    retry = next(event for event in journal if event.get("event") == "stop_to_entry_retry")
    assert retry["deal_id"] == "deal-2"
    assert retry["leg_target"] == 2
    assert retry["retry_attempt"] == 2
    assert retry["trigger"] == "next_closed_bar"


def test_external_htf_snapshot_is_retained_without_affecting_execution() -> None:
    journal: list[dict[str, object]] = []
    gateway = Gateway()
    tai, _manager = _external_runner(
        gateway,
        signal_provider=_RetainedExternalSignals(),
        journal=journal.append,
    )
    snapshot = {
        "timeframe": "18",
        "bar_open_time": "2026-12-24T06:00:00+00:00",
        "bar_closed": False,
        "bar_state": "forming",
        "ha_open": "100.1",
        "ha_close": "100.4",
        "ema_value": "99.8",
        "ema_period": 200,
        "refresh_ready": True,
        "source": "alert_payload",
        "captured_at": "2026-12-24T06:01:00+00:00",
        "missing_fields": [],
    }
    assert tai.on_external_signal(Direction.BUY, htf_snapshot=snapshot).action == "SUBMITTED"
    external = next(event for event in journal if event.get("event") == "external_signal")
    assert external["htf_snapshot"] == snapshot
    entry = next(event for event in journal if event.get("event") == "entry")
    retained = entry["trade_retention"]
    assert isinstance(retained, dict)
    assert retained["htf_snapshot"] == snapshot
    assert len(_manager.submits) == 1


def test_external_htf_snapshot_unavailable_is_retained_as_null() -> None:
    journal: list[dict[str, object]] = []
    gateway = Gateway()
    tai, _manager = _external_runner(
        gateway,
        signal_provider=_RetainedExternalSignals(),
        journal=journal.append,
    )
    assert tai.on_external_signal(Direction.BUY, htf_snapshot=None).action == "SUBMITTED"
    entry = next(event for event in journal if event.get("event") == "entry")
    retained = entry["trade_retention"]
    assert isinstance(retained, dict)
    assert retained["htf_snapshot"] is None


def test_htf_snapshot_cannot_change_order_request_or_guardian_inputs() -> None:
    plain_gateway = Gateway()
    plain, plain_manager = _external_runner(
        plain_gateway,
        signal_provider=_RetainedExternalSignals(),
    )
    snapshot_gateway = Gateway()
    with_snapshot, snapshot_manager = _external_runner(
        snapshot_gateway,
        signal_provider=_RetainedExternalSignals(),
    )
    malicious_but_observational = {
        "timeframe": "999",
        "bar_open_time": "not-used-for-execution",
        "bar_closed": True,
        "bar_state": "closed",
        "ha_open": "-999999",
        "ha_close": "999999",
        "ema_value": "0",
        "ema_period": 1,
        "refresh_ready": False,
        "source": "alert_payload",
        "missing_fields": [],
    }
    assert plain.on_external_signal(Direction.BUY).action == "SUBMITTED"
    assert (
        with_snapshot.on_external_signal(
            Direction.BUY, htf_snapshot=malicious_but_observational
        ).action
        == "SUBMITTED"
    )
    assert plain_manager.submits[0][1] == snapshot_manager.submits[0][1]
    assert plain_manager.guardian_inputs == snapshot_manager.guardian_inputs


def test_market_context_is_retained_without_affecting_guardian_inputs() -> None:
    journal: list[dict[str, object]] = []
    plain_gateway = Gateway()
    plain, plain_manager = _external_runner(plain_gateway)
    context_gateway = Gateway()
    with_context, context_manager = _external_runner(
        context_gateway,
        journal=journal.append,
    )
    context = build_market_context(
        {
            "source": "alert_payload",
            "volume": {"volume": "12", "relative_volume": "1.4"},
            "news": {"event_id": "redacted-id", "impact": "high", "payload": "drop-me"},
        },
        captured_at="2026-12-24T10:00:00+00:00",
        timeframe="3m",
        alert_id="alert-1",
        direction="BUY",
    )
    assert plain.on_external_signal(Direction.BUY).action == "SUBMITTED"
    assert (
        with_context.on_external_signal(Direction.BUY, market_context=context).action == "SUBMITTED"
    )
    assert plain_manager.guardian_inputs == context_manager.guardian_inputs
    external = next(event for event in journal if event.get("event") == "external_signal")
    entry = next(event for event in journal if event.get("event") == "entry")
    assert external["market_context"]["volume"] == context["volume"]
    assert external["market_context"]["news"] == context["news"]
    assert entry["trade_retention"]["market_context"]["volume"] == context["volume"]
    assert entry["trade_retention"]["market_context"]["news"] == context["news"]
    assert "payload" not in context["news"]


def test_market_context_unavailable_sections_are_explicit() -> None:
    context = build_market_context(captured_at="2026-12-24T10:00:00+00:00")
    assert set(context["missing_fields"]) == {
        "volume",
        "spread_slippage",
        "session",
        "news",
        "indicator_state",
        "exit_cost_model",
    }
    for name in context["missing_fields"]:
        assert context[name]["value"] is None
        assert context[name]["missing_reason"]


def test_market_context_captures_session_and_spread_from_alert_path() -> None:
    class ReferenceAwareSignals(_ExternalSignals):
        def external_signal(self, direction, rules, **_kwargs):
            return super().external_signal(direction, rules)

    journal: list[dict[str, object]] = []
    tai, manager = _external_runner(
        Gateway(),
        journal=journal.append,
        market_open=lambda _now: True,
        signal_provider=ReferenceAwareSignals(),
    )
    context = build_market_context(
        captured_at="2026-12-24T10:00:00+00:00",
        source="alert_payload",
        timeframe="3m",
        alert_id="alert-2",
        direction="BUY",
    )

    assert (
        tai.on_external_signal(
            Direction.BUY,
            reference_price=Decimal("100"),
            market_context=context,
        ).action
        == "SUBMITTED"
    )
    external = next(event for event in journal if event.get("event") == "external_signal")
    assert external["market_context"]["session"]["market_open"] is True
    assert external["market_context"]["session"]["epic"] == "NSXUSD"
    entry = next(event for event in journal if event.get("event") == "entry")
    retained = entry["trade_retention"]["market_context"]
    assert retained["spread_slippage"]["bid"] == "100"
    assert retained["spread_slippage"]["ask"] == "100.5"
    assert retained["spread_slippage"]["spread_points"] == "0.5"
    assert retained["spread_slippage"]["reference_price"] == "100"
    assert retained["spread_slippage"]["accepted_entry"] == "100.5"
    assert retained["spread_slippage"]["signed_slippage_points"] == "0.5"
    assert "session" not in retained["missing_fields"]
    assert "spread_slippage" not in retained["missing_fields"]
    assert manager.guardian_inputs[0][4] == Decimal("100.5")


def test_external_alert_falls_back_to_the_already_retained_recorder_volume() -> None:
    journal: list[dict[str, object]] = []
    tai, _manager = _external_runner(Gateway(), journal=journal.append)
    tai._last_bar = ClosedBar(
        datetime(2026, 12, 24, 10, 0, tzinfo=UTC),
        "NSXUSD",
        Decimal("100"),
        Decimal("101"),
        Decimal("99"),
        Decimal("100"),
        volume=Decimal("12"),
    )
    assert tai.on_external_signal(Direction.BUY).action == "SUBMITTED"
    external = next(event for event in journal if event.get("event") == "external_signal")
    context = external["market_context"]
    assert context["volume"]["volume"] == "12"
    assert context["volume"]["bar_open_time"] == "2026-12-24T10:00:00+00:00"
    assert context["volume"]["source"] == "recorder_last_closed_bar"
