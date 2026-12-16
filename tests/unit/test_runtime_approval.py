# ruff: noqa: E501
"""Approval and execution adapters keep the agent graph fail closed."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from trader.agents.graph import GuardianDecision
from trader.agents.graph import TradeIntent as GraphTradeIntent
from trader.execution.brokers.base import Direction, OrderRequest
from trader.risk.guardian import (
    AccountState,
    MarketSnapshot,
    RiskDecision,
    SizingEstimate,
)
from trader.runtime.approval import (
    GuardianInputs,
    PnlLossGuard,
    ProtectivePositionManager,
    RuntimeApproval,
    RuntimeExecutor,
    RuntimeReconciler,
)


class Guardian:
    def __init__(self, decision: RiskDecision) -> None:
        self.decision = decision

    def evaluate(self, *_args: object, **_kwargs: object) -> RiskDecision:
        return self.decision


def _inputs() -> GuardianInputs:
    now = datetime(2026, 10, 7, 12, tzinfo=UTC)
    return GuardianInputs(
        market=MarketSnapshot(
            latest_data_at=now,
            market_open=True,
            in_break=False,
            bid=Decimal("99.9"),
            ask=Decimal("100.1"),
            atr=Decimal("1"),
        ),
        account=AccountState(
            equity=Decimal("10000"),
            day_start_equity=Decimal("10000"),
            week_start_equity=Decimal("10000"),
            peak_equity=Decimal("10000"),
            daily_pnl=Decimal("0"),
            weekly_pnl=Decimal("0"),
            margin_used=Decimal("0"),
            notional_exposure=Decimal("0"),
            orders_last_hour=0,
            consecutive_losses=0,
            last_loss_at=None,
        ),
        sizing=SizingEstimate(Decimal("1"), Decimal("10"), Decimal("10"), Decimal("100")),
        stage_size_cap=Decimal("2"),
        trade_quality_score=Decimal("0.9"),
        now=now,
    )


def _intent() -> GraphTradeIntent:
    return GraphTradeIntent(
        instrument="NAS100",
        direction="BUY",
        entry_type="market",
        entry_level=Decimal("100"),
        stop_level=Decimal("99"),
        target_levels=(Decimal("102"),),
        time_horizon="intraday",
        thesis="fixture",
        confidence=0.9,
    )


def test_approval_binds_exact_order_and_rejects_a_mutation() -> None:
    approval = RuntimeApproval(Guardian(RiskDecision(True, Decimal("1"), (), ())))
    decision = asyncio.run(approval.evaluate(_intent(), _inputs(), "cycle-1"))
    assert decision.approved and decision.approved_size == Decimal("1")

    exact = OrderRequest(
        "cycle-1",
        "NAS100",
        Direction.BUY,
        Decimal("1"),
        Decimal("100"),
        Decimal("99"),
        Decimal("102"),
    )
    assert approval(exact, "cycle-1").decision.approved
    changed = OrderRequest(
        "cycle-2",
        "NAS100",
        Direction.BUY,
        Decimal("1"),
        Decimal("100"),
        Decimal("99"),
        Decimal("102"),
    )
    assert not approval(changed, "cycle-1").decision.approved


def test_missing_context_cannot_approve() -> None:
    approval = RuntimeApproval(Guardian(RiskDecision(True, Decimal("1"), (), ())))
    decision = asyncio.run(approval.evaluate(_intent(), object(), "cycle-1"))
    assert not decision.approved
    assert "guardian_context_or_sizing_missing" in decision.reasons


def test_executor_only_calls_order_manager() -> None:
    class Manager:
        def __init__(self) -> None:
            self.calls: list[tuple[str, OrderRequest]] = []

        def submit(self, cycle_id: str, order: OrderRequest) -> object:
            self.calls.append((cycle_id, order))
            return type("Receipt", (), {"deal_reference": "paper-open-1"})()

    manager = Manager()
    outcome = asyncio.run(
        RuntimeExecutor(manager).execute(
            _intent(), GuardianDecision(approved=True, approved_size=Decimal("1")), "cycle-1"
        )
    )
    assert outcome.status == "submitted"
    assert manager.calls[0][1].client_order_id == "cycle-1"


def test_executor_labels_pause_and_invalid_order_separately() -> None:
    class Manager:
        def __init__(self, error: Exception) -> None:
            self.error = error

        def submit(self, _cycle_id: str, _order: OrderRequest) -> object:
            raise self.error

    from trader.execution.manager import ExecutionPaused

    paused = asyncio.run(
        RuntimeExecutor(Manager(ExecutionPaused("paused"))).execute(
            _intent(), GuardianDecision(approved=True, approved_size=Decimal("1")), "cycle-1"
        )
    )
    invalid = asyncio.run(
        RuntimeExecutor(Manager(ValueError("invalid"))).execute(
            _intent(), GuardianDecision(approved=True, approved_size=Decimal("1")), "cycle-2"
        )
    )
    assert paused.reason == "execution_paused"
    assert invalid.reason == "order_invalid"


def test_pnl_guard_persists_baseline_and_pauses_on_restart() -> None:
    class Broker:
        equity = Decimal("100")

        def get_account(self) -> dict[str, Decimal]:
            return {"equity": self.equity}

    class Journal:
        def __init__(self) -> None:
            self.snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    class Writer:
        def __init__(self) -> None:
            self.mode = None

        def set(self, mode: object) -> None:
            self.mode = mode

    broker, journal, writer, alerts = Broker(), Journal(), Writer(), []
    first = PnlLossGuard(
        broker,
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=writer,
        alert=alerts.append,
        journal=journal,
    )
    first(())
    broker.equity = Decimal("97")
    restarted = PnlLossGuard(
        broker,
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=writer,
        alert=alerts.append,
        journal=journal,
    )
    import pytest

    with pytest.raises(RuntimeError, match="pnl_limit_daily"):
        restarted(())
    assert writer.mode is not None
    assert alerts == ["pnl_limit_daily"]
    observed = restarted.soak_observation()
    assert Decimal(str(observed["daily_loss_pct"])) == Decimal("3")
    assert Decimal(str(observed["daily_loss_limit_pct"])) == Decimal("2")


def test_pnl_guard_uses_closed_trade_pnl_instead_of_balance_delta() -> None:
    class Broker:
        def get_account(self) -> dict[str, Decimal]:
            return {"equity": Decimal("1000")}

    class Journal:
        snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    alerts: list[str] = []
    guard = PnlLossGuard(
        Broker(),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=None,
        alert=alerts.append,
        journal=Journal(),
        realized_pnl_provider=lambda _start: Decimal("4.69"),
    )
    guard(())
    assert alerts == []


def test_pnl_guard_uses_riyadh_day_boundary_for_closed_trade_pnl() -> None:
    class Broker:
        def get_account(self) -> dict[str, Decimal]:
            return {"equity": Decimal("1000")}

    class Journal:
        snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    starts: list[datetime] = []

    def realized(start: datetime) -> Decimal:
        starts.append(start)
        return Decimal("0")

    guard = PnlLossGuard(
        Broker(),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=None,
        alert=lambda _message: None,
        journal=Journal(),
        realized_pnl_provider=realized,
        clock=lambda: datetime(2026, 11, 17, 1, 0, tzinfo=UTC),
    )
    guard(())
    assert starts[0] == datetime(2026, 11, 16, 21, tzinfo=UTC)


def test_pnl_guard_override_only_relaxes_loss_limits() -> None:
    class Broker:
        def get_account(self) -> dict[str, Decimal]:
            return {"equity": Decimal("1000")}

    class Journal:
        snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    class Override:
        def risk_override_active(self) -> bool:
            return True

    alerts: list[str] = []
    guard = PnlLossGuard(
        Broker(),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=None,
        alert=alerts.append,
        journal=Journal(),
        realized_pnl_provider=lambda _start: Decimal("-100"),
        risk_override_source=Override(),
    )
    guard(())
    assert alerts == []


def test_tradingview_mode_loss_limits_do_not_pause_and_other_modes_still_do() -> None:
    class Broker:
        def get_account(self) -> dict[str, Decimal]:
            return {"equity": Decimal("1000")}

    class Journal:
        snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    def build(skip: bool, alerts: list[str]) -> PnlLossGuard:
        return PnlLossGuard(
            Broker(),
            max_daily_loss_pct=Decimal("2"),
            max_weekly_loss_pct=Decimal("5"),
            control_writer=None,
            alert=alerts.append,
            journal=Journal(),
            realized_pnl_provider=lambda _start: Decimal("-100"),
            skip_limits=skip,
        )

    skipped: list[str] = []
    build(True, skipped)(())
    assert skipped == []
    enforced: list[str] = []
    import pytest

    with pytest.raises(RuntimeError, match="pnl_limit"):
        build(False, enforced)(())
    assert enforced


def test_tradingview_skip_applies_only_to_a_paper_demo_account() -> None:
    from types import SimpleNamespace

    from trader.runtime.approval import tradingview_skips_limits

    demo = SimpleNamespace(
        tradingview_skips_risk_limits=True,
        broker_env="demo",
        trading_mode="paper",
        live_trading_enabled=False,
    )
    assert tradingview_skips_limits(demo) is True
    assert (
        tradingview_skips_limits(SimpleNamespace(**{**vars(demo), "broker_env": "live"})) is False
    )
    assert (
        tradingview_skips_limits(SimpleNamespace(**{**vars(demo), "live_trading_enabled": True}))
        is False
    )
    assert (
        tradingview_skips_limits(
            SimpleNamespace(**{**vars(demo), "tradingview_skips_risk_limits": False})
        )
        is False
    )


def test_position_manager_and_reconciler_alert_on_safety_mismatch() -> None:
    class Writer:
        def __init__(self) -> None:
            self.calls = 0

        def set(self, _mode: object) -> None:
            self.calls += 1

    writer, alerts = Writer(), []
    manager = ProtectivePositionManager(object(), control_writer=writer, alert=alerts.append)
    import pytest

    from trader.execution.brokers.base import Position

    position = Position("deal", "NAS100", Direction.BUY, Decimal("1"), Decimal("100"), None, None)
    with pytest.raises(RuntimeError, match="position_without_server_stop"):
        manager((position,))
    assert writer.calls == 1 and alerts == ["position_without_server_stop"]
    assert manager.soak_observation() == {"open_position_without_broker_stop": True}

    class Journal:
        def records(self) -> tuple[dict[str, object], ...]:
            return ()

    class Broker:
        def get_positions(self) -> tuple[Position, ...]:
            return (position,)

    reconciler = RuntimeReconciler(Journal(), Broker(), alert=alerts.append)
    assert not reconciler.reconcile()
    assert alerts[-1] == "broker_journal_mismatch"
    assert reconciler.soak_observation()["reconciliation_mismatch_age_seconds"] >= 0


def test_real_agent_graph_paper_fixture_routes_one_trade_through_order_manager(tmp_path) -> None:
    """The offline graph can submit only after the real Guardian approves it."""
    import json

    from sqlalchemy import create_engine

    from trader.agents.graph import AgentGraph, CycleInput
    from trader.agents.llm.client import LLMClient
    from trader.agents.llm.ledger import SqlUsageLedger
    from trader.agents.llm.providers import MockLLM
    from trader.agents.llm.types import ProviderReply
    from trader.core.audit import AuditEvent
    from trader.core.db import tables
    from trader.execution.brokers.paper import PaperBroker, PaperExecutionCosts
    from trader.execution.control import ControlMode, ControlUnavailable
    from trader.execution.journal import ExecutionJournal
    from trader.execution.manager import OrderManager
    from trader.risk.guardian import RiskGuardian, RiskLimits
    from trader.runtime.approval import PnlLossGuard, ProtectivePositionManager

    class Audit:
        def __init__(self) -> None:
            self.events: list[AuditEvent] = []

        def append(self, event: AuditEvent) -> None:
            self.events.append(event)

    class Lease:
        def acquire(self) -> None: ...

        def check(self) -> None: ...

    class Controls:
        def __init__(self) -> None:
            self.available = True

        def read(self) -> ControlMode:
            if not self.available:
                raise ControlUnavailable("redis unavailable")
            return ControlMode.RUN

        def set(self, _mode: ControlMode) -> None: ...

    engine = create_engine(f"sqlite:///{tmp_path / 'graph.db'}")
    tables["trade_intents"].create(engine)
    tables["snapshots"].create(engine)
    journal = ExecutionJournal(engine)
    audit = Audit()
    broker = PaperBroker(
        starting_cash=Decimal("10000"),
        currency="USD",
        costs=PaperExecutionCosts(
            spread_points={"NAS100": Decimal("1")},
            slippage_points={"NAS100": Decimal("0")},
        ),
    )
    limits = RiskLimits(
        risk_per_trade_pct=Decimal("0.5"),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        max_drawdown_pct=Decimal("10"),
        max_open_positions_total=3,
        max_open_positions_per_instrument=2,
        max_combined_risk_pct=Decimal("1"),
        max_margin_usage_pct=Decimal("40"),
        max_effective_leverage=Decimal("5"),
        min_reward_risk=Decimal("1.5"),
        min_stop_atr=Decimal("0.5"),
        max_stop_atr=Decimal("3"),
        max_spread_atr_ratio=Decimal("0.2"),
        stale_data_max_seconds=20,
        max_orders_per_hour=600,
        blackout_before_min=30,
        blackout_after_min=15,
        consecutive_loss_pause=4,
        loss_cooldown_minutes=30,
        min_trade_quality_score=Decimal("0.7"),
    )
    guardian = RiskGuardian(limits, audit, canonical_symbols={"NAS100"})
    context = _inputs()
    approval = RuntimeApproval(guardian, context_provider=lambda *_args: context)
    controls = Controls()
    manager = OrderManager(
        broker,
        journal,
        Lease(),
        Lease(),
        approval,
        PnlLossGuard(
            broker,
            max_daily_loss_pct=Decimal("2"),
            max_weekly_loss_pct=Decimal("5"),
            control_writer=Controls(),
            alert=lambda _message: None,
            journal=journal,
        ),
        lambda _message: None,
        controls,
        controls,
        ProtectivePositionManager(broker, control_writer=Controls(), alert=lambda _message: None),
    )
    manager.startup()

    def reply(value: dict[str, object]) -> ProviderReply:
        return ProviderReply(json.dumps(value), 1, 1)

    responses = [
        reply({"items": [], "flags": []}),
        reply(
            {
                "bias": "long",
                "confidence": 0.9,
                "regime": "trending_up",
                "timeframe_agreement": "aligned",
                "key_levels": [],
                "risks": [],
                "flags": [],
            }
        ),
        reply(
            {"event_risk": "none", "upcoming_events": [], "backdrop": [], "claims": [], "flags": []}
        ),
        reply(
            {
                "action": "TRADE",
                "intent": {
                    "instrument": "NAS100",
                    "direction": "BUY",
                    "entry_type": "market",
                    "entry_level": "100",
                    "stop_level": "99",
                    "target_levels": ["102"],
                    "time_horizon": "1h",
                    "thesis": "fixture",
                    "confidence": 0.9,
                },
                "thesis": "fixture",
                "confidence": 0.9,
                "no_trade_reason": None,
            }
        ),
        reply({"verdict": "approve", "objections": [], "strongest_reason": "", "flags": []}),
    ]
    llm = MockLLM(responses)
    llm_config = {
        "tiers": {
            "cheap": {
                "provider": "cheap",
                "model": "cheap",
                "max_input_tokens": 50000,
                "max_output_tokens": 1000,
                "input_usd_per_million": 1,
                "output_usd_per_million": 1,
            }
        },
        "roles": {
            role: "cheap"
            for role in (
                "data_summarizer",
                "technical_analyst",
                "news_macro_analyst",
                "strategist",
                "critic",
            )
        },
        "fallback": {},
        "health_probe": {
            "interval_minutes": 15,
            "timeout_seconds": 1,
            "failures_to_open": 3,
            "cooldown_minutes": 5,
        },
    }
    client = LLMClient(
        config=llm_config,
        providers={"cheap": llm},
        ledger=SqlUsageLedger(engine, daily_cap_usd=Decimal("4"), monthly_cap_usd=Decimal("80")),
    )
    graph = AgentGraph(
        llm=client, audit=audit, guardian=approval, executor=RuntimeExecutor(manager)
    )
    result = asyncio.run(
        graph.run(
            CycleInput(
                cycle_id="cycle-1",
                event="bar_close",
                event_id="event-1",
                instrument="NAS100",
                snapshot_json='{"price":100}',
                research=(),
                guardian_context={},
            )
        )
    )
    assert result.action == "TRADE", (
        result,
        [(e.event_type, getattr(e, "payload", None)) for e in audit.events],
    )
    assert len(broker.get_positions()) == 1
    assert broker.get_positions()[0].stop_level == Decimal("99")
    assert any(event.event_type == "risk.decision" for event in audit.events)
    assert all(event.cycle_id == "cycle-1" for event in audit.events)

    # A Guardian rejection must not reserve or submit another order.
    context = replace(context, account=replace(context.account, paused=True))
    rejected_graph = AgentGraph(
        llm=LLMClient(
            config=llm_config,
            providers={"cheap": MockLLM(responses)},
            ledger=SqlUsageLedger(
                engine, daily_cap_usd=Decimal("4"), monthly_cap_usd=Decimal("80")
            ),
        ),
        audit=audit,
        guardian=approval,
        executor=RuntimeExecutor(manager),
    )
    rejected = asyncio.run(
        rejected_graph.run(
            CycleInput(
                cycle_id="cycle-2",
                event="bar_close",
                event_id="event-2",
                instrument="NAS100",
                snapshot_json='{"price":100}',
                research=(),
                guardian_context={},
            )
        )
    )
    assert rejected.action == "NO_TRADE"
    assert rejected.reason == "guardian_rejected"
    assert len(broker.get_positions()) == 1

    # A Redis/control outage fails closed before the broker is called.
    context = replace(context, account=replace(context.account, paused=False))
    controls.available = False
    blocked_graph = AgentGraph(
        llm=LLMClient(
            config=llm_config,
            providers={"cheap": MockLLM(responses)},
            ledger=SqlUsageLedger(
                engine, daily_cap_usd=Decimal("4"), monthly_cap_usd=Decimal("80")
            ),
        ),
        audit=audit,
        guardian=approval,
        executor=RuntimeExecutor(manager),
    )
    blocked = asyncio.run(
        blocked_graph.run(
            CycleInput(
                cycle_id="cycle-3",
                event="bar_close",
                event_id="event-3",
                instrument="NAS100",
                snapshot_json='{"price":100}',
                research=(),
                guardian_context={},
            )
        )
    )
    assert blocked.action == "NO_TRADE"
    assert blocked.execution is not None
    assert blocked.execution.reason == "execution_paused"
    assert len(broker.get_positions()) == 1


def test_loss_guard_keeps_shared_baseline_fields_and_peak() -> None:
    class Broker:
        def get_account(self) -> dict[str, object]:
            return {"equity": "100"}

        def get_positions(self) -> list[object]:
            return []

    class Journal:
        def __init__(self) -> None:
            self.snapshot: dict[str, object] | None = {
                "day": datetime.now(UTC).date().isoformat(),
                "week": "x",
                "day_equity": "100",
                "week_equity": "100",
                "peak_equity": "120",
                "consecutive_losses": 2,
                "last_loss_at": "2026-10-07T10:00:00+00:00",
            }

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    journal = Journal()
    guard = PnlLossGuard(
        Broker(),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=object(),
        alert=lambda _m: None,
        journal=journal,
    )
    guard(())
    assert journal.snapshot is not None
    assert journal.snapshot["peak_equity"] == "120"
    assert journal.snapshot["consecutive_losses"] == 2
    assert journal.snapshot["last_loss_at"] == "2026-10-07T10:00:00+00:00"


def test_loss_guard_cash_flows_shift_peak_without_hiding_trading_loss() -> None:
    import pytest

    class Broker:
        def __init__(self) -> None:
            self.equity = Decimal("100")
            self.realized = Decimal("0")

        def get_account(self) -> dict[str, object]:
            return {"equity": str(self.equity)}

        def get_positions(self) -> list[object]:
            return []

    class Journal:
        def __init__(self) -> None:
            self.snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    broker, journal = Broker(), Journal()
    flows: list[tuple[datetime, Decimal]] = []
    now = [datetime(2026, 10, 7, 12, tzinfo=UTC)]
    guard = PnlLossGuard(
        broker,
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=None,
        alert=lambda _message: None,
        journal=journal,
        realized_pnl_provider=lambda _start: broker.realized,
        cash_flow_provider=lambda start, end: sum(
            (amount for when, amount in flows if start < when <= end), Decimal("0")
        ),
        clock=lambda: now[0],
    )
    guard(())

    def step(equity: str, flow: str | None = None) -> None:
        now[0] += timedelta(minutes=1)
        if flow is not None:
            flows.append((now[0], Decimal(flow)))
        broker.equity = Decimal(equity)
        guard(())

    step("110", "10")
    assert guard._peak_equity == Decimal("110")
    step("100", "-10")
    assert guard._peak_equity == Decimal("100")

    broker.realized = Decimal("-3")
    with pytest.raises(RuntimeError, match="pnl_limit_daily"):
        step("97")
    assert guard._peak_equity == Decimal("100")


def test_loss_guard_keeps_the_mark_when_cash_flow_history_fails() -> None:
    class Broker:
        def get_account(self) -> dict[str, object]:
            return {"equity": "100"}

    class Journal:
        snapshot: dict[str, object] | None = None

        def get_snapshot(self, _snapshot_id: str) -> dict[str, object] | None:
            return self.snapshot

        def save_snapshot(self, _snapshot_id: str, payload: dict[str, object]) -> None:
            self.snapshot = payload

    journal = Journal()
    guard = PnlLossGuard(
        Broker(),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        control_writer=None,
        alert=lambda _message: None,
        journal=journal,
        cash_flow_provider=lambda _start, _end: (_ for _ in ()).throw(
            RuntimeError("history unavailable")
        ),
    )
    guard(())
    assert journal.snapshot is not None
    seeded = (journal.snapshot["peak_equity"], journal.snapshot["peak_at"])
    guard(())  # a history outage must not fail reconciliation
    assert (journal.snapshot["peak_equity"], journal.snapshot["peak_at"]) == seeded


def _guarded_stack(
    tmp_path,
    *,
    bid="99.95",
    ask="100.05",
    bypass_guardian=False,
    bypass_relaxed=False,
    skip_drawdown_relaxed=False,
    market_open=True,
    market_in_break=False,
    equity=Decimal("10000"),
    peak_equity=Decimal("10000"),
    drawdown_halt_active=False,
    context_provider=None,
    safety_context_provider=None,
):
    """Real Guardian + RuntimeApproval + GuardedEntrySubmitter + OrderManager + paper broker."""
    from sqlalchemy import create_engine

    from trader.core.db import tables
    from trader.execution.brokers.paper import PaperBroker, PaperExecutionCosts
    from trader.execution.control import ControlMode
    from trader.execution.journal import ExecutionJournal
    from trader.execution.manager import OrderManager
    from trader.risk.guardian import RiskGuardian, RiskLimits
    from trader.runtime.approval import GuardedEntrySubmitter

    class Audit:
        def append(self, _event: object) -> None: ...

    class Lease:
        def acquire(self) -> None: ...

        def check(self) -> None: ...

    class Controls:
        def read(self) -> ControlMode:
            return ControlMode.RUN

        def set(self, _mode: ControlMode) -> None: ...

    class Broker(PaperBroker):
        calls = 0

        def place_order(self, order):
            self.calls += 1
            return super().place_order(order)

    engine = create_engine(f"sqlite:///{tmp_path / 'guarded.db'}")
    tables["trade_intents"].create(engine)
    tables["snapshots"].create(engine)
    journal = ExecutionJournal(engine)
    broker = Broker(
        starting_cash=Decimal("10000"),
        currency="USD",
        costs=PaperExecutionCosts(
            spread_points={"US100": Decimal("0.1")},
            slippage_points={"US100": Decimal("0")},
        ),
    )
    limits = RiskLimits(
        risk_per_trade_pct=Decimal("0.5"),
        max_daily_loss_pct=Decimal("2"),
        max_weekly_loss_pct=Decimal("5"),
        max_drawdown_pct=Decimal("10"),
        max_open_positions_total=3,
        max_open_positions_per_instrument=2,
        max_combined_risk_pct=Decimal("1"),
        max_margin_usage_pct=Decimal("40"),
        max_effective_leverage=Decimal("5"),
        min_reward_risk=Decimal("1.5"),
        min_stop_atr=Decimal("0.5"),
        max_stop_atr=Decimal("3"),
        max_spread_atr_ratio=Decimal("0.2"),
        stale_data_max_seconds=20,
        max_orders_per_hour=600,
        blackout_before_min=30,
        blackout_after_min=15,
        consecutive_loss_pause=4,
        loss_cooldown_minutes=30,
        min_trade_quality_score=Decimal("0.7"),
    )
    guardian = RiskGuardian(limits, Audit(), canonical_symbols={"NAS100"})
    base = _inputs()
    market = replace(
        base.market,
        bid=Decimal(bid),
        ask=Decimal(ask),
        market_open=market_open,
        in_break=market_in_break,
    )
    account = replace(
        base.account,
        equity=equity,
        peak_equity=peak_equity,
        drawdown_halt_active=drawdown_halt_active,
    )
    context = replace(base, market=market, account=account)
    approval = RuntimeApproval(
        guardian,
        context_provider=context_provider or (lambda *_args: context),
        safety_context_provider=safety_context_provider,
    )
    controls = Controls()
    manager = OrderManager(
        broker,
        journal,
        Lease(),
        Lease(),
        approval,
        PnlLossGuard(
            broker,
            max_daily_loss_pct=Decimal("2"),
            max_weekly_loss_pct=Decimal("5"),
            control_writer=controls,
            alert=lambda _message: None,
            journal=journal,
        ),
        lambda _message: None,
        controls,
        controls,
        ProtectivePositionManager(broker, control_writer=controls, alert=lambda _message: None),
    )
    manager.startup()
    submitter = GuardedEntrySubmitter(
        approval,
        manager,
        lambda epic: "NAS100",
        bypass_guardian=bypass_guardian,
        bypass_relaxed=bypass_relaxed,
        skip_drawdown_relaxed=skip_drawdown_relaxed,
    )
    return submitter, manager, broker


def _us100_order(size="3"):
    return OrderRequest(
        "cycle-1",
        "US100",
        Direction.BUY,
        Decimal(size),
        Decimal("100"),
        Decimal("99"),
        Decimal("102"),
    )


def test_strategy_entry_is_guardian_approved_capped_and_reaches_the_broker(tmp_path) -> None:
    submitter, manager, broker = _guarded_stack(tmp_path)
    receipt = submitter.submit("cycle-1", _us100_order("3"))
    assert receipt is not None
    assert broker.calls == 1
    assert receipt.position.epic == "US100"
    assert receipt.position.size == Decimal("1")  # capped at the Guardian's approved size
    assert not manager.paused


def test_paper_demo_guardian_bypass_preserves_requested_size(tmp_path) -> None:
    submitter, manager, broker = _guarded_stack(tmp_path, bypass_guardian=True)
    receipt = submitter.submit("cycle-1", _us100_order("3"))
    assert receipt is not None
    assert broker.calls == 1
    assert receipt.position.size == Decimal("3")
    assert not manager.paused


def test_tradingview_entry_keeps_the_requested_size_but_other_entries_stay_guarded(
    tmp_path,
) -> None:
    submitter, manager, broker = _guarded_stack(tmp_path, bypass_relaxed=True)
    receipt = submitter.submit_relaxed("cycle-1", _us100_order("3"))
    assert receipt is not None and receipt.position.size == Decimal("3")
    assert not manager.paused

    second = tmp_path / "second"
    second.mkdir()
    guarded, _manager, _broker = _guarded_stack(second, bypass_relaxed=True)
    from trader.execution.manager import ExecutionPaused

    try:
        capped = guarded.submit("cycle-2", _us100_order("3"))
    except ExecutionPaused:
        capped = None
    assert capped is None or capped.position.size < Decimal("3")


def test_tradingview_relaxed_entry_still_enforces_market_and_drawdown_safety(tmp_path) -> None:
    import pytest

    from trader.execution.manager import ExecutionPaused

    closed_path = tmp_path / "closed"
    closed_path.mkdir()
    closed, _manager, broker = _guarded_stack(closed_path, bypass_relaxed=True, market_open=False)
    with pytest.raises(ExecutionPaused, match="market_open"):
        closed.submit_relaxed("cycle-closed", _us100_order("1"))
    assert broker.calls == 0

    halt_path = tmp_path / "halt"
    halt_path.mkdir()
    halted, _manager, broker = _guarded_stack(
        halt_path, bypass_relaxed=True, drawdown_halt_active=True
    )
    with pytest.raises(ExecutionPaused, match="drawdown"):
        halted.submit_relaxed("cycle-halt", _us100_order("1"))
    assert broker.calls == 0

    drawdown_path = tmp_path / "drawdown"
    drawdown_path.mkdir()
    drawdown, _manager, broker = _guarded_stack(
        drawdown_path,
        bypass_relaxed=True,
        equity=Decimal("9000"),
        peak_equity=Decimal("10000"),
    )
    with pytest.raises(ExecutionPaused, match="drawdown"):
        drawdown.submit_relaxed("cycle-drawdown", _us100_order("1"))
    assert broker.calls == 0

    break_path = tmp_path / "break"
    break_path.mkdir()
    in_break, _manager, broker = _guarded_stack(
        break_path, bypass_relaxed=True, market_open=True, market_in_break=True
    )
    with pytest.raises(ExecutionPaused, match="market_open"):
        in_break.submit_relaxed("cycle-break", _us100_order("1"))
    assert broker.calls == 0


def test_tradingview_relaxed_three_legs_still_enforce_safety(tmp_path) -> None:
    import pytest

    from trader.execution.manager import ExecutionPaused

    path = tmp_path / "legs"
    path.mkdir()
    submitter, _manager, broker = _guarded_stack(path, bypass_relaxed=True, market_open=False)
    orders = tuple(
        replace(_us100_order(size), client_order_id=f"cycle-legs-tp{index}")
        for index, size in enumerate(("0.4", "0.3", "0.3"), start=1)
    )
    with pytest.raises(ExecutionPaused, match="market_open"):
        submitter.submit_legs(
            "cycle-legs",
            orders,
            total_size=Decimal("1"),
            target_levels=(Decimal("102"), Decimal("103"), Decimal("104")),
            relaxed=True,
        )
    assert broker.calls == 0


def test_tradingview_safety_only_does_not_require_sizing_or_recorder(tmp_path) -> None:
    """The relaxed signal path reads only account drawdown and broker hours."""
    path = tmp_path / "minimal"
    path.mkdir()
    safe_context = replace(_inputs(), sizing=None, open_positions=())
    submitter, _manager, broker = _guarded_stack(
        path,
        bypass_relaxed=True,
        context_provider=lambda *_args: (_ for _ in ()).throw(
            RuntimeError("stale recorder and sizing")
        ),
        safety_context_provider=lambda *_args: safe_context,
    )
    receipt = submitter.submit_relaxed("cycle-1", _us100_order("1"))
    assert receipt is not None and broker.calls == 1


def test_tradingview_safety_only_fails_closed_when_account_or_hours_unreadable(tmp_path) -> None:
    import pytest

    from trader.execution.manager import ExecutionPaused

    path = tmp_path / "unreadable"
    path.mkdir()
    submitter, _manager, broker = _guarded_stack(
        path,
        bypass_relaxed=True,
        safety_context_provider=lambda *_args: (_ for _ in ()).throw(
            RuntimeError("broker account unavailable")
        ),
    )
    with pytest.raises(ExecutionPaused, match="guardian_context_or_sizing_missing"):
        submitter.submit_relaxed("cycle-unreadable", _us100_order("1"))
    assert broker.calls == 0


@pytest.mark.parametrize(
    "cycle_id",
    (
        "cycle-1",
        "tai-tv-20261216T011805-US100-retry",
        "tai-tv-20261216T011805-GOLD-retry",
    ),
)
def test_three_leg_entry_resplits_when_guardian_caps_total_size(tmp_path, cycle_id) -> None:
    from trader.execution.manager import bounded_leg_cycle_id

    submitter, manager, broker = _guarded_stack(tmp_path)
    orders = (
        _us100_order("1.2"),
        _us100_order("0.9"),
        _us100_order("0.9"),
    )
    orders = tuple(
        replace(order, client_order_id=bounded_leg_cycle_id(cycle_id, index))
        for index, order in enumerate(orders, start=1)
    )
    receipts = submitter.submit_legs(
        cycle_id,
        orders,
        total_size=Decimal("3"),
        target_levels=(Decimal("102"), Decimal("103"), Decimal("104")),
        size_step=Decimal("0.001"),
    )
    assert len(receipts) == 3
    assert broker.calls == 3
    assert sum(position.size for position in broker._positions.values()) == Decimal("1")
    assert not manager.paused


def test_guardian_refusal_is_a_veto_not_a_latched_pause(tmp_path) -> None:
    import pytest

    from trader.execution.manager import ExecutionPaused

    # a 1.0-wide quote against ATR 1 breaks the 0.2 spread/ATR rule
    submitter, manager, broker = _guarded_stack(tmp_path, bid="99.5", ask="100.5")
    with pytest.raises(ExecutionPaused, match="guardian rejected"):
        submitter.submit("cycle-1", _us100_order("1"))
    assert broker.calls == 0
    assert not manager.paused


def test_direct_manager_submit_without_guardian_binding_is_refused(tmp_path) -> None:
    """Documents the old defect: no Guardian evaluation means no approval."""
    import pytest

    from trader.execution.manager import ExecutionPaused

    _submitter, manager, broker = _guarded_stack(tmp_path)
    with pytest.raises(ExecutionPaused):
        manager.submit("cycle-1", _us100_order("1"))
    assert broker.calls == 0


def test_tai_decisions_are_persisted_with_decimal_and_datetime_values() -> None:
    import json

    from trader.api.app import _tai_audit_journal

    written = []

    def append(event):
        json.dumps(dict(event.payload), allow_nan=False)  # must be plain JSON
        written.append(event)

    journal = _tai_audit_journal(append)
    journal(
        {
            "event": "order_refused",
            "reason": "spread_too_wide",
            "spread": Decimal("2.1"),
            "at": datetime(2026, 10, 28, 1, 39, tzinfo=UTC),
        }
    )
    assert written[0].event_type == "order_refused"
    assert written[0].payload["spread"] == "2.1"


def test_tai_audit_write_failure_never_raises() -> None:
    from trader.api.app import _tai_audit_journal

    def broken(_event):
        raise OSError("database down")

    _tai_audit_journal(broken)({"event": "entry"})
    _tai_audit_journal(None)({"event": "entry"})


def test_tradingview_demo_entries_skip_the_drawdown_halt_but_not_market_open(tmp_path) -> None:
    """Owner decision D-100: a drawdown at or past the limit no longer stops a TradingView entry."""
    import pytest

    from trader.execution.manager import ExecutionPaused

    accepted_path = tmp_path / "accepted"
    accepted_path.mkdir()
    submitter, _manager, broker = _guarded_stack(
        accepted_path,
        bypass_relaxed=True,
        skip_drawdown_relaxed=True,
        equity=Decimal("9000"),
        peak_equity=Decimal("10000"),
        drawdown_halt_active=True,
    )
    receipt = submitter.submit_relaxed("cycle-1", _us100_order("1"))  # the order carries cycle-1
    assert receipt is not None and broker.calls == 1

    closed_path = tmp_path / "closed"
    closed_path.mkdir()
    closed, _manager, broker = _guarded_stack(
        closed_path,
        bypass_relaxed=True,
        skip_drawdown_relaxed=True,
        market_open=False,
        equity=Decimal("9000"),
        peak_equity=Decimal("10000"),
    )
    with pytest.raises(ExecutionPaused, match="market_open"):
        closed.submit_relaxed("cycle-closed", _us100_order("1"))
    assert broker.calls == 0

    other_path = tmp_path / "other"
    other_path.mkdir()
    other, _manager, broker = _guarded_stack(
        other_path,
        bypass_relaxed=True,
        skip_drawdown_relaxed=True,
        equity=Decimal("9000"),
        peak_equity=Decimal("10000"),
    )
    with pytest.raises(ExecutionPaused, match="drawdown"):
        other.submit("cycle-not-tradingview", _us100_order("1"))  # not a TradingView entry
    assert broker.calls == 0


def test_the_drawdown_skip_is_fenced_to_paper_demo_with_live_off() -> None:
    from types import SimpleNamespace

    from trader.runtime.approval import tradingview_skips_drawdown

    def settings(**changes):
        base = {
            "tradingview_skips_drawdown_halt": True,
            "broker_env": "demo",
            "trading_mode": "paper",
            "live_trading_enabled": False,
        }
        return SimpleNamespace(**{**base, **changes})

    assert tradingview_skips_drawdown(settings())
    assert not tradingview_skips_drawdown(settings(tradingview_skips_drawdown_halt=False))
    assert not tradingview_skips_drawdown(settings(broker_env="live"))
    assert not tradingview_skips_drawdown(settings(trading_mode="live"))
    assert not tradingview_skips_drawdown(settings(live_trading_enabled=True))
