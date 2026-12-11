"""Adapters that bind the typed agent graph to the deterministic execution path.

The agent graph and the phase 2 risk code intentionally use different models.
The graph speaks in proposals, while :class:`RiskGuardian` requires a fully
valued account and market context.  This module is the only translation
boundary.  It also keeps the Guardian decision bound to the exact order that
the OrderManager receives, so an agent cannot approve a changed order.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import ROUND_DOWN, Decimal
from typing import Any

from trader.agents.graph import (
    ExecutionOutcome,
    GuardianDecision,
)
from trader.agents.graph import (
    TradeIntent as GraphTradeIntent,
)
from trader.execution.brokers.base import Direction, OrderRequest, Position
from trader.execution.control import ControlMode
from trader.execution.manager import BoundApproval, ExecutionPaused
from trader.risk.guardian import (
    AccountState,
    MarketSnapshot,
    OpenPosition,
    RiskDecision,
    RiskGuardian,
    SizingEstimate,
    TradeIntent,
)
from trader.runtime.calendar import trading_day, trading_week
from trader.runtime.peak import CashFlowUnavailable, resolve_peak

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GuardianInputs:
    """Trusted, deterministic inputs supplied to one graph cycle."""

    market: MarketSnapshot
    account: AccountState
    open_positions: tuple[OpenPosition, ...] = ()
    sizing: SizingEstimate | None = None
    stage_size_cap: Decimal | None = None
    trade_quality_score: Decimal | None = None
    now: datetime | None = None

    def timestamp(self) -> datetime:
        value = self.now or datetime.now(UTC)
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Guardian timestamp must be timezone-aware")
        return value


def _reject(reason: str, *, details: Mapping[str, Any] | None = None) -> GuardianDecision:
    return GuardianDecision(approved=False, reasons=(reason,), details=dict(details or {}))


def _inputs(value: object) -> GuardianInputs | None:
    if isinstance(value, GuardianInputs):
        return value
    if not isinstance(value, Mapping):
        return None
    try:
        market = value["market"]
        account = value["account"]
        if not isinstance(market, MarketSnapshot) or not isinstance(account, AccountState):
            return None
        positions = value.get("open_positions", ())
        if not isinstance(positions, Sequence) or isinstance(positions, str | bytes):
            return None
        if any(not isinstance(position, OpenPosition) for position in positions):
            return None
        return GuardianInputs(
            market=market,
            account=account,
            open_positions=tuple(positions),
            sizing=value.get("sizing") if isinstance(value.get("sizing"), SizingEstimate) else None,
            stage_size_cap=value.get("stage_size_cap")
            if isinstance(value.get("stage_size_cap"), Decimal)
            else None,
            trade_quality_score=value.get("trade_quality_score")
            if isinstance(value.get("trade_quality_score"), Decimal)
            else None,
            now=value.get("now") if isinstance(value.get("now"), datetime) else None,
        )
    except (KeyError, TypeError, ValueError):
        return None


def legacy_intent(intent: GraphTradeIntent) -> TradeIntent:
    """Convert a graph proposal without allowing it to choose a size."""

    return TradeIntent(
        instrument=intent.instrument,
        direction="buy" if intent.direction == "BUY" else "sell",
        entry_price=intent.entry_level,
        stop_loss=intent.stop_level,
        take_profit=intent.target_levels[0] if intent.target_levels else None,
    )


def order_from_intent(
    intent: GraphTradeIntent,
    *,
    size: Decimal,
    cycle_id: str,
) -> OrderRequest:
    """Build the immutable execution request from a Guardian-approved proposal."""

    return OrderRequest(
        client_order_id=cycle_id,
        epic=intent.instrument,
        direction=Direction(intent.direction),
        size=size,
        reference_price=intent.entry_level,
        stop_level=intent.stop_level,
        profit_level=intent.target_levels[0] if intent.target_levels else None,
    )


def tradingview_skips_limits(settings: Any) -> bool:
    """True only for a paper/demo account with live trading off, and only when switched on."""
    return bool(
        getattr(settings, "tradingview_skips_risk_limits", False)
        and getattr(settings, "broker_env", None) == "demo"
        and getattr(settings, "trading_mode", None) == "paper"
        and not getattr(settings, "live_trading_enabled", False)
    )


def tradingview_skips_drawdown(settings: Any) -> bool:
    """Owner decision D-100: TradingView demo entries are not stopped by the drawdown halt.

    Same fence as ``tradingview_skips_limits``: only a paper/demo account with live trading off.
    """
    return bool(
        getattr(settings, "tradingview_skips_drawdown_halt", False)
        and getattr(settings, "broker_env", None) == "demo"
        and getattr(settings, "trading_mode", None) == "paper"
        and not getattr(settings, "live_trading_enabled", False)
    )


SAFETY_RULES = ("drawdown", "market_open")


class RuntimeApproval:
    """Async graph Guardian plus exact-order approval callback for OrderManager."""

    def __init__(
        self,
        guardian: RiskGuardian,
        *,
        context_provider: Callable[..., GuardianInputs | None] | None = None,
        safety_context_provider: Callable[..., GuardianInputs | None] | None = None,
    ) -> None:
        self.guardian = guardian
        self._context_provider = context_provider
        self._safety_context_provider = safety_context_provider
        self._bound: dict[str, BoundApproval] = {}

    def _context(
        self,
        cycle_id: str,
        supplied: object,
        intent: GraphTradeIntent,
        *,
        safety_only: bool = False,
    ) -> GuardianInputs | None:
        value = _inputs(supplied)
        if value is not None:
            return value
        provider = (
            self._safety_context_provider if safety_only else None
        ) or self._context_provider
        if provider is not None:
            try:
                return provider(cycle_id, intent)
            except TypeError:
                try:
                    return provider(cycle_id)
                except Exception:  # noqa: BLE001 - unavailable trusted inputs fail closed
                    LOGGER.warning("Guardian context provider unavailable", exc_info=True)
                    return None
            except Exception:  # noqa: BLE001 - unavailable trusted inputs fail closed
                LOGGER.warning("Guardian context provider unavailable", exc_info=True)
                return None
        return None

    async def evaluate(
        self, intent: GraphTradeIntent, context: object, cycle_id: str
    ) -> GuardianDecision:
        return self.evaluate_sync(intent, context, cycle_id)

    def evaluate_sync(
        self,
        intent: GraphTradeIntent,
        context: object,
        cycle_id: str,
        *,
        relaxed: bool = False,
        safety_only: bool = False,
        safety_rules: tuple[str, ...] = SAFETY_RULES,
    ) -> GuardianDecision:
        inputs = self._context(cycle_id, context, intent, safety_only=safety_only)
        if inputs is None or (not safety_only and inputs.sizing is None):
            return _reject("guardian_context_or_sizing_missing")
        try:
            guardian = self.guardian
            if relaxed:
                make_relaxed = getattr(guardian, "with_soft_filters_off", None)
                guardian = make_relaxed() if callable(make_relaxed) else guardian
            decision = guardian.evaluate(
                legacy_intent(intent),
                inputs.market,
                inputs.account,
                inputs.open_positions,
                inputs.sizing,
                stage_size_cap=inputs.stage_size_cap,
                trade_quality_score=inputs.trade_quality_score,
                now=inputs.timestamp(),
                cycle_id=cycle_id,
                only_rules=safety_rules if safety_only else None,
            )
        except Exception:
            LOGGER.exception("Guardian evaluation failed; rejecting cycle")
            return _reject("guardian_evaluation_failed")
        if decision.approved and decision.approved_size is not None:
            try:
                order = order_from_intent(intent, size=decision.approved_size, cycle_id=cycle_id)
                self._bound[cycle_id] = BoundApproval(order, cycle_id, decision)
            except (TypeError, ValueError):
                return _reject("guardian_order_binding_failed")
        return GuardianDecision(
            approved=decision.approved,
            approved_size=decision.approved_size,
            reasons=decision.reasons,
            details={
                "rules_checked": decision.rules_checked,
                "halt_system": decision.halt_system,
                "audit_written": decision.audit_written,
            },
        )

    def __call__(self, order: OrderRequest, cycle_id: str) -> BoundApproval:
        bound = self._bound.pop(cycle_id, None)
        if bound is None or bound.order != order:
            return BoundApproval(
                order,
                cycle_id,
                RiskDecision(
                    approved=False,
                    approved_size=None,
                    reasons=("guardian_order_binding_missing",),
                    rules_checked=(),
                ),
            )
        return bound


class GuardedEntrySubmitter:
    """Ask the Risk Guardian about an exact order, then submit through OrderManager.

    Deterministic strategies (the Tai demo) build an order themselves and used to
    call ``OrderManager.submit`` directly, which then found no stored Guardian
    approval and latched a pause.  This adapter runs the same Guardian evaluation
    the agent graph uses, caps the size at the Guardian's approved size, binds the
    approval to the exact order, and only then calls the manager.  A Guardian
    refusal is raised before the manager is touched, so it never latches a pause.
    """

    def __init__(
        self,
        approval: RuntimeApproval,
        manager: Any,
        canonical: Callable[[str], str] = lambda epic: epic,
        *,
        bypass_guardian: bool = False,
        bypass_relaxed: bool = False,
        skip_drawdown_relaxed: bool = False,
    ) -> None:
        self._approval = approval
        self._manager = manager
        self._canonical = canonical
        self._bypass_guardian = bypass_guardian
        # An owner TradingView signal skips the Guardian's sizing and loss rules (paper/demo only).
        self._bypass_relaxed = bypass_relaxed
        # Owner decision D-100: the same signals are also not stopped by the drawdown halt.
        self._skip_drawdown_relaxed = skip_drawdown_relaxed

    def _bypassing(self, relaxed: bool) -> bool:
        return self._bypass_guardian or (relaxed and self._bypass_relaxed)

    def _safety_check(
        self, intent: GraphTradeIntent, cycle_id: str, *, relaxed: bool = False
    ) -> GuardianDecision:
        """Enforce market-open (and drawdown, unless D-100 applies) on a paper/demo size bypass."""
        rules = ("market_open",) if relaxed and self._skip_drawdown_relaxed else SAFETY_RULES
        return self._approval.evaluate_sync(
            intent, None, cycle_id, safety_only=True, safety_rules=rules
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self._manager, name)

    def submit_relaxed(self, cycle_id: str, order: OrderRequest) -> Any:
        """Entry for an owner-directed signal: account-safety rules only (see the Guardian)."""
        return self.submit(cycle_id, order, relaxed=True)

    def submit(self, cycle_id: str, order: OrderRequest, *, relaxed: bool = False) -> Any:
        started = time.perf_counter()
        if order.stop_level is None or order.profit_level is None:
            raise ExecutionPaused("guardian rejected: stop and target are required")
        try:
            intent = GraphTradeIntent(
                instrument=self._canonical(order.epic),
                direction=order.direction.value,
                entry_type="market",
                entry_level=order.reference_price,
                stop_level=order.stop_level,
                target_levels=(order.profit_level,),
                time_horizon="intraday",
                thesis="deterministic strategy entry",
                confidence=1.0,
            )
        except (TypeError, ValueError):
            raise ExecutionPaused("guardian rejected: order could not be described") from None
        if self._bypassing(relaxed):
            safety = self._safety_check(intent, cycle_id, relaxed=relaxed)
            if not safety.approved:
                reasons = ",".join(safety.reasons) or "safety_rule_rejected"
                raise ExecutionPaused(f"guardian safety rejected: {reasons}")
            risk_decision = RiskDecision(
                approved=True,
                approved_size=order.size,
                reasons=("paper_demo_guardian_bypassed",),
                rules_checked=("paper_demo_sizing_bypass",),
                audit_written=True,
            )
            decision = GuardianDecision(
                approved=True,
                approved_size=order.size,
                reasons=("paper_demo_guardian_bypassed",),
                details={
                    "rules_checked": ("paper_demo_sizing_bypass",),
                    "audit_written": True,
                },
            )
            bound = BoundApproval(order, cycle_id, risk_decision)
            self._approval._bound[cycle_id] = bound
            LOGGER.warning(
                "paper/demo Guardian sizing bypass enabled cycle_id=%s size=%s",
                cycle_id,
                order.size,
            )
        else:
            decision = self._approval.evaluate_sync(intent, None, cycle_id, relaxed=relaxed)
            if cycle_id in self._approval._bound:
                bound = self._approval._bound.pop(cycle_id)
            else:
                bound = None
        if not decision.approved or decision.approved_size is None or bound is None:
            reasons = ",".join(decision.reasons) or "no_reason"
            raise ExecutionPaused(f"guardian rejected: {reasons}")
        size = min(order.size, decision.approved_size)
        if size <= 0:
            raise ExecutionPaused("guardian rejected: approved size is zero")
        final = replace(order, size=size)
        self._approval._bound[cycle_id] = BoundApproval(
            final, cycle_id, replace(bound.decision, approved_size=size)
        )
        LOGGER.info(
            "guardian submit timing cycle_id=%s evaluation_ms=%.1f approved_size=%s",
            cycle_id,
            (time.perf_counter() - started) * 1000,
            size,
        )
        try:
            return self._manager.submit(cycle_id, final)
        finally:
            self._approval._bound.pop(cycle_id, None)

    def submit_legs(
        self,
        cycle_id: str,
        orders: Sequence[OrderRequest],
        *,
        total_size: Decimal,
        target_levels: tuple[Decimal, Decimal, Decimal],
        size_step: Decimal | None = None,
        relaxed: bool = False,
    ) -> Sequence[Any] | None:
        """Submit three legs after one aggregate Guardian decision.

        Each leg keeps its own broker-side target and protective stop.  The
        manager still performs its normal execution lease, reconciliation and
        idempotency checks for every leg, but the expensive Guardian decision
        is evaluated once for the aggregate intent.
        """
        started = time.perf_counter()
        if len(orders) != 3 or len(target_levels) != 3:
            raise ExecutionPaused("three-leg submission requires exactly three orders")
        if any(order.stop_level is None or order.profit_level is None for order in orders):
            raise ExecutionPaused("guardian rejected: every leg needs stop and target")
        first = orders[0]
        try:
            intent = GraphTradeIntent(
                instrument=self._canonical(first.epic),
                direction=first.direction.value,
                entry_type="market",
                entry_level=first.reference_price,
                stop_level=first.stop_level,
                target_levels=target_levels,
                time_horizon="intraday",
                thesis="deterministic three-leg strategy entry",
                confidence=1.0,
            )
        except (TypeError, ValueError):
            raise ExecutionPaused("guardian rejected: order could not be described") from None
        if self._bypassing(relaxed):
            safety = self._safety_check(intent, cycle_id, relaxed=relaxed)
            if not safety.approved:
                reasons = ",".join(safety.reasons) or "safety_rule_rejected"
                raise ExecutionPaused(f"guardian safety rejected: {reasons}")
            risk_decision = RiskDecision(
                approved=True,
                approved_size=total_size,
                reasons=("paper_demo_guardian_bypassed",),
                rules_checked=("paper_demo_sizing_bypass",),
                audit_written=True,
            )
            decision = GuardianDecision(
                approved=True,
                approved_size=total_size,
                reasons=("paper_demo_guardian_bypassed",),
                details={
                    "rules_checked": ("paper_demo_sizing_bypass",),
                    "audit_written": True,
                },
            )
            bound = BoundApproval(
                replace(orders[0], size=total_size),
                cycle_id,
                risk_decision,
            )
            self._approval._bound[cycle_id] = bound
            LOGGER.warning(
                "paper/demo Guardian sizing bypass enabled cycle_id=%s total_size=%s",
                cycle_id,
                total_size,
            )
        else:
            decision = self._approval.evaluate_sync(intent, None, cycle_id, relaxed=relaxed)
            if cycle_id in self._approval._bound:
                bound = self._approval._bound.pop(cycle_id)
            else:
                bound = None
        if not decision.approved or decision.approved_size is None or bound is None:
            reasons = ",".join(decision.reasons) or "no_reason"
            raise ExecutionPaused(f"guardian rejected: {reasons}")
        approved_total = min(total_size, decision.approved_size)
        submission_orders = tuple(orders)
        if approved_total != total_size:
            step = size_step or Decimal("0.001")
            if step <= 0:
                raise ExecutionPaused("guardian rejected: invalid three-leg size step")
            first_size = (approved_total * orders[0].size / total_size / step).to_integral_value(
                rounding=ROUND_DOWN
            ) * step
            second_size = (approved_total * orders[1].size / total_size / step).to_integral_value(
                rounding=ROUND_DOWN
            ) * step
            last_size = approved_total - first_size - second_size
            sizes = (first_size, second_size, last_size)
            if any(
                size <= 0 or (size / step) != (size / step).to_integral_value() for size in sizes
            ):
                raise ExecutionPaused("guardian rejected: approved three-leg size cannot be split")
            submission_orders = tuple(
                replace(order, size=size) for order, size in zip(orders, sizes, strict=True)
            )
        LOGGER.info(
            "guardian submit timing cycle_id=%s evaluation_ms=%.1f approved_size=%s legs=3",
            cycle_id,
            (time.perf_counter() - started) * 1000,
            approved_total,
        )
        receipts: list[Any] = []
        try:
            for index, order in enumerate(submission_orders, start=1):
                leg_cycle = f"{cycle_id}-tp{index}"
                self._approval._bound[leg_cycle] = BoundApproval(
                    order,
                    leg_cycle,
                    replace(bound.decision, approved_size=order.size),
                )
            batch_submit = getattr(self._manager, "submit_batch", None)
            if callable(batch_submit):
                receipts.extend(batch_submit(cycle_id, submission_orders))
            else:
                for index, order in enumerate(submission_orders, start=1):
                    receipts.append(self._manager.submit(f"{cycle_id}-tp{index}", order))
            return tuple(receipts)
        except Exception:
            # If a later leg fails, close already confirmed legs immediately;
            # never leave a partially-created three-leg group unattended.
            broker = getattr(self._manager, "_broker", None)
            for receipt in receipts:
                position = getattr(receipt, "position", None)
                deal_id = getattr(position, "deal_id", None)
                if broker is not None and deal_id:
                    try:
                        broker.close_position(deal_id)
                    except Exception:
                        LOGGER.exception("three-leg rollback close failed")
            raise
        finally:
            self._approval._bound.pop(cycle_id, None)
            for index in range(1, 4):
                self._approval._bound.pop(f"{cycle_id}-tp{index}", None)


class RuntimeExecutor:
    """Graph executor that can only submit through the OrderManager."""

    def __init__(self, order_manager: Any) -> None:
        self.order_manager = order_manager

    async def execute(
        self,
        intent: GraphTradeIntent,
        decision: GuardianDecision,
        cycle_id: str,
    ) -> ExecutionOutcome:
        if not decision.approved or decision.approved_size is None:
            return ExecutionOutcome(status="rejected", reason="guardian_rejected")
        try:
            order = order_from_intent(intent, size=decision.approved_size, cycle_id=cycle_id)
            receipt = self.order_manager.submit(cycle_id, order)
            if receipt is None:
                return ExecutionOutcome(status="rejected", reason="duplicate_cycle")
            return ExecutionOutcome(status="submitted", reference=receipt.deal_reference)
        except ExecutionPaused:
            return ExecutionOutcome(status="failed", reason="execution_paused")
        except ValueError:
            return ExecutionOutcome(status="failed", reason="order_invalid")
        except RuntimeError:
            return ExecutionOutcome(status="failed", reason="execution_failed")
        except Exception:
            LOGGER.exception("execution adapter failed closed")
            return ExecutionOutcome(status="failed", reason="execution_failed")


class PnlLossGuard:
    """Deterministic daily/weekly loss gate used by OrderManager reconciliation."""

    def __init__(
        self,
        broker: Any,
        *,
        max_daily_loss_pct: Decimal,
        max_weekly_loss_pct: Decimal,
        control_writer: Any | None,
        alert: Callable[[str], None],
        journal: object | None = None,
        realized_pnl_provider: Callable[[datetime], Decimal] | None = None,
        cash_flow_provider: Callable[[datetime, datetime], Decimal] | None = None,
        risk_override_source: object | None = None,
        skip_limits: bool = False,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        # True while TradingView drives the entries: the loss percentages are still measured and
        # reported, but they no longer latch a pause (owner decision 2026-11-30, demo only).
        self.skip_limits = skip_limits
        self.broker = broker
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_weekly_loss_pct = max_weekly_loss_pct
        self.control_writer = control_writer
        self.alert = alert
        self.journal = journal
        # When available, use the broker-backed closed-trade ledger for loss
        # checks.  Balance deltas can include deposits/withdrawals and must not
        # be treated as realized trading P&L (T-278).
        self.realized_pnl_provider = realized_pnl_provider
        # Net non-trading cash flow (deposits positive, withdrawals negative)
        # shifts the stored peak without hiding trading losses.
        self.cash_flow_provider = cash_flow_provider
        self.risk_override_source = risk_override_source
        self.clock = clock
        self._day_baseline: Decimal | None = None
        self._week_baseline: Decimal | None = None
        self._peak_equity: Decimal | None = None
        self._baseline_day: str | None = None
        self._baseline_week: str | None = None
        self._daily_loss_pct: Decimal | None = None

    def _load_or_store_baseline(self, equity: Decimal) -> tuple[Decimal, Decimal]:
        now = self.clock().astimezone(UTC)
        day, _day_start = trading_day(now)
        week, _week_start = trading_week(now)
        snapshot: Any = None
        getter = getattr(self.journal, "get_snapshot", None)
        if callable(getter):
            snapshot = getter("runtime:pnl-baseline")
        stored: dict[str, Any] = dict(snapshot) if isinstance(snapshot, Mapping) else {}

        def stored_value(*names: str) -> Decimal | None:
            for name in names:
                if name in stored:
                    try:
                        value = Decimal(str(stored[name]))
                    except (ArithmeticError, TypeError, ValueError):
                        return None
                    return value if value.is_finite() and value > 0 else None
            return None

        day_base = stored_value("day_equity", "day_start_equity")
        week_base = stored_value("week_equity", "week_start_equity")
        stored_day, stored_week = stored.get("day"), stored.get("week")
        if day_base is None and self._baseline_day == day:
            day_base, stored_day = self._day_baseline, day
        if week_base is None and self._baseline_week == week:
            week_base, stored_week = self._week_baseline, week
        if day_base is None or stored_day != day:
            day_base = equity
        if week_base is None or stored_week != week:
            week_base = equity
        peak_fields: dict[str, object] = {}
        if self.cash_flow_provider is None:
            value = max(stored_value("peak_equity") or equity, self._peak_equity or equity, equity)
            peak_fields = {"peak_equity": str(value), "peak_at": now.isoformat()}
        else:
            try:
                peak = resolve_peak(stored, equity, now, self.cash_flow_provider)
            except CashFlowUnavailable:
                # The loss checks here do not use the peak, so a history outage must not
                # fail reconciliation. Keep the stored mark; entries still fail closed.
                LOGGER.warning("cash-flow history unavailable; equity peak left unchanged")
                value = self._peak_equity or equity
                peak_fields = {k: stored[k] for k in ("peak_equity", "peak_at") if k in stored}
            else:
                value = peak.value
                peak_fields = {
                    "peak_equity": str(peak.mark),
                    "peak_at": peak.marked_at.isoformat(),
                }
        self._day_baseline, self._week_baseline, self._peak_equity = day_base, week_base, value
        self._baseline_day, self._baseline_week = day, week
        saver = getattr(self.journal, "save_snapshot", None)
        if callable(saver):
            merged = {
                key: stored[key] for key in ("consecutive_losses", "last_loss_at") if key in stored
            }
            merged.update(
                {
                    "day_equity": str(day_base),
                    "week_equity": str(week_base),
                    **peak_fields,
                    "day": day,
                    "week": week,
                }
            )
            saver("runtime:pnl-baseline", merged)
        assert self._day_baseline is not None and self._week_baseline is not None
        return self._day_baseline, self._week_baseline

    def _risk_override_active(self) -> bool:
        if self.skip_limits:
            return True
        source = self.risk_override_source
        active = getattr(source, "risk_override_active", None)
        if not callable(active):
            return False
        try:
            return bool(active())
        except Exception:  # noqa: BLE001 - an unavailable override fails closed
            return False

    def risk_override_active(self) -> bool:
        """Expose the bounded override state to reconciliation self-healing."""

        return self._risk_override_active()

    def __call__(self, _positions: Sequence[Position]) -> None:
        now = self.clock().astimezone(UTC)
        account = self.broker.get_account()
        raw_equity = (
            account.get("equity", account.get("balance")) if isinstance(account, Mapping) else None
        )
        try:
            equity = Decimal(str(raw_equity))
        except (ArithmeticError, TypeError, ValueError):
            equity = Decimal("NaN")
        if not equity.is_finite() or equity <= 0:
            raise RuntimeError("account equity is unavailable")
        day_baseline, week_baseline = self._load_or_store_baseline(equity)
        daily = account.get("daily_pnl") if isinstance(account, Mapping) else None
        weekly = account.get("weekly_pnl") if isinstance(account, Mapping) else None
        try:
            if self.realized_pnl_provider is not None:
                day_start = trading_day(now)[1]
                week_start = trading_week(now)[1]
                daily_pnl = self.realized_pnl_provider(day_start)
                weekly_pnl = self.realized_pnl_provider(week_start)
            else:
                daily_pnl = Decimal(str(daily)) if daily is not None else equity - day_baseline
                weekly_pnl = Decimal(str(weekly)) if weekly is not None else equity - week_baseline
        except (ArithmeticError, TypeError, ValueError):
            raise RuntimeError("account P&L is unavailable") from None
        breached = []
        override = self._risk_override_active()
        for name, pnl, baseline, limit in (
            ("daily", daily_pnl, day_baseline, self.max_daily_loss_pct),
            ("weekly", weekly_pnl, week_baseline, self.max_weekly_loss_pct),
        ):
            if not isinstance(pnl, Decimal) or pnl.is_nan() or pnl.is_infinite():
                raise RuntimeError(f"{name} P&L is unavailable")
            if (
                not (override and name in {"daily", "weekly"})
                and max(Decimal(0), -pnl) / baseline * 100 >= limit
            ):
                breached.append(name)
        self._daily_loss_pct = max(Decimal(0), -daily_pnl) / day_baseline * 100
        if breached:
            if self.control_writer is not None:
                self.control_writer.set(ControlMode.PAUSE)
            reason = "pnl_limit_" + "_and_".join(breached)
            self.alert(reason)
            raise RuntimeError(reason)

    def soak_observation(self) -> Mapping[str, object]:
        """Expose the last real account loss calculation to the soak feed."""

        if self._daily_loss_pct is None:
            return {}
        return {
            "daily_loss_pct": str(self._daily_loss_pct),
            "daily_loss_limit_pct": str(self.max_daily_loss_pct),
        }


class ProtectivePositionManager:
    """Keep every broker position protected; never creates a new entry."""

    def __init__(
        self, broker: Any, *, control_writer: Any | None, alert: Callable[[str], None]
    ) -> None:
        self.broker = broker
        self.control_writer = control_writer
        self.alert = alert
        self._missing_stop: bool | None = None

    def __call__(self, positions: Sequence[Position]) -> None:
        self._missing_stop = any(position.stop_level is None for position in positions)
        for position in positions:
            if position.stop_level is not None:
                continue
            if self.control_writer is not None:
                self.control_writer.set(ControlMode.PAUSE)
            self.alert("position_without_server_stop")
            raise RuntimeError("position_without_server_stop")

    def soak_observation(self) -> Mapping[str, object]:
        if self._missing_stop is None:
            return {}
        return {"open_position_without_broker_stop": self._missing_stop}


class RuntimeReconciler:
    """Small read-model reconciler used alongside OrderManager's hard gate."""

    def __init__(
        self,
        journal: Any,
        broker: Any,
        *,
        alert: Callable[[str], None],
        soak_monitor: Any | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.journal = journal
        self.broker = broker
        self.alert = alert
        self.soak_monitor = soak_monitor
        self._clock = clock
        self._mismatch_since: datetime | None = None

    def reconcile(self) -> bool:
        now = self._clock().astimezone(UTC)
        try:
            positions = tuple(self.broker.get_positions())
            records = tuple(self.journal.records())
            known = {record.get("deal_id") for record in records if record.get("deal_id")}
            valid = all(
                position.deal_id in known and position.stop_level is not None
                for position in positions
            )
        except Exception:
            valid = False
        if not valid:
            if self._mismatch_since is None:
                self._mismatch_since = now
            record = getattr(self.soak_monitor, "record_reconciliation_mismatch", None)
            if callable(record):
                record()
            self.alert("broker_journal_mismatch")
        else:
            self._mismatch_since = None
        return valid

    def soak_observation(self) -> Mapping[str, object]:
        if self._mismatch_since is None:
            return {"reconciliation_mismatch_age_seconds": 0.0}
        age = max(0.0, (self._clock().astimezone(UTC) - self._mismatch_since).total_seconds())
        return {"reconciliation_mismatch_age_seconds": age}

    def reconcile_pnl(
        self,
        trades: Sequence[Any],
        *,
        starting_balance: Decimal,
        currency: str,
        broker: Any | None = None,
        tolerance: Decimal = Decimal("0.01"),
    ) -> object:
        """Delegate P&L math while keeping this reconciler's journal attached."""

        from trader.execution.reconciliation import reconcile_pnl

        account = broker or self.broker
        figures = account.get_account()
        from trader.execution.pnl import BrokerAccountFigures

        if not isinstance(figures, Mapping):
            raise ValueError("broker account figures are unavailable")
        normalized = BrokerAccountFigures(
            balance=Decimal(str(figures["balance"])),
            equity=Decimal(str(figures["equity"])),
            currency=str(figures.get("currency", currency)),
            margin_used=Decimal(str(figures.get("margin_used", "0"))),
            notional_exposure=Decimal(str(figures.get("notional_exposure", "0"))),
        )
        return reconcile_pnl(
            trades,
            self.journal,
            starting_balance=starting_balance,
            currency=currency,
            broker=normalized,
            tolerance=tolerance,
        )


__all__ = [
    "GuardianInputs",
    "PnlLossGuard",
    "ProtectivePositionManager",
    "RuntimeApproval",
    "RuntimeExecutor",
    "RuntimeReconciler",
    "legacy_intent",
    "order_from_intent",
]
