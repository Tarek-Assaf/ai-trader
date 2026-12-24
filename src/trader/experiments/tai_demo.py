"""Owner-directed Tai demo experiment, fail-closed and mockable.

This module is deliberately a small adapter around the existing execution
boundary.  It computes no position size and never calls a broker to submit an
entry: the injected ``OrderManager`` owns Guardian approval and reservation.
The first real demo run must still be enabled by the owner after deployment.
"""

from __future__ import annotations

import inspect
import json
import logging
import os
import re
import tempfile
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from hashlib import sha256
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

from trader.execution.brokers.base import Direction, OrderRequest, Position
from trader.execution.control import ControlMode
from trader.execution.manager import ExecutionPaused, bounded_leg_cycle_id
from trader.experiments.plain_reasons import blocked_signal_text, refusal_text
from trader.experiments.start_balance import StartBalanceStore, StartBalanceUnreadable
from trader.reports.market_context import build_market_context, enrich_market_context

LOGGER = logging.getLogger(__name__)
RIYADH = ZoneInfo("Asia/Riyadh")
EXPERIMENT_LABEL = "Tai port, owner-directed demo experiment, loosely matched to the owner"
# Q-075 = A: refuse entries when the live quote consumes more than one quarter
# of the stop distance or two broker ticks, whichever is wider.
SPREAD_RISK_FRACTION = Decimal("0.25")
MIN_SPREAD_TICKS = Decimal("2")
BLOCKED_SIGNAL_REMINDER_SECONDS = 6 * 60 * 60


class TaiDemoRefused(RuntimeError):
    """Raised when the demo experiment is not explicitly enabled."""


@dataclass(frozen=True, slots=True)
class TaiDemoSettings:
    """The three independent startup gates for the owner-directed experiment."""

    broker_env: str
    trading_mode: str
    live_trading_enabled: bool
    experiment_enabled: bool
    # Kept immediately after the four startup gates so the existing positional
    # test fixtures can opt into/out of dry-run without shifting sizing fields.
    dry_run: bool = False
    base_lot: Decimal = Decimal("0.1")
    # Zero means "take it from the account": the runner records the balance the first time it
    # sizes a trade (see start_balance.py).  A positive value is an explicit owner override.
    start_balance: Decimal = Decimal("1000")
    # When enabled, one Guardian decision is used to submit three independent
    # same-direction market legs (40/30/30) with TP1/TP2/TP3 respectively.
    # It remains disabled by default until the broker account mode is verified.
    three_legs: bool = False
    # Human-facing label included on every Tai notification.  Keep this field
    # last so existing positional construction in callers/tests remains stable.
    account_label: str = "01 Main Account"
    # Explicit paper/demo sizing experiment; live trading is rejected by the
    # runtime wiring before a runner can be created with this enabled.
    bypass_guardian: bool = False

    @property
    def three_leg_approval_text(self) -> str:
        if self.bypass_guardian:
            return "paper/demo sizing bypass (Guardian cap disabled)"
        return "one Guardian approval"

    @property
    def enabled(self) -> bool:
        return (
            self.broker_env == "demo"
            and self.trading_mode == "paper"
            and not self.live_trading_enabled
            and self.experiment_enabled
        )

    def __post_init__(self) -> None:
        if (
            not isinstance(self.base_lot, Decimal)
            or not self.base_lot.is_finite()
            or self.base_lot <= 0
        ):
            raise ValueError("base_lot must be a positive finite Decimal")
        if (
            not isinstance(self.start_balance, Decimal)
            or not self.start_balance.is_finite()
            or self.start_balance < 0
        ):
            raise ValueError("start_balance must be a finite Decimal of zero or more")

    @classmethod
    def from_settings(cls, settings: object) -> TaiDemoSettings:
        raw_start = getattr(settings, "tai_demo_start_balance", None)
        # Missing/blank configuration means the standard $1,000 baseline;
        # explicit zero remains the opt-in automatic broker-recorded mode.
        start = Decimal("1000") if raw_start in (None, "") else Decimal(str(raw_start))
        return cls(
            broker_env=str(getattr(settings, "broker_env", "")),
            trading_mode=str(getattr(settings, "trading_mode", "")),
            live_trading_enabled=bool(getattr(settings, "live_trading_enabled", True)),
            experiment_enabled=bool(getattr(settings, "tai_demo_experiment", False)),
            base_lot=Decimal(str(getattr(settings, "tai_demo_base_lot", "0.1"))),
            # Zero (unset) means automatic: the runner records the account balance itself.
            start_balance=start if start > 0 else Decimal("0"),
            dry_run=bool(getattr(settings, "tai_demo_dry_run", True)),
            three_legs=bool(getattr(settings, "tai_demo_three_legs", False)),
            account_label=(
                str(
                    getattr(settings, "account_label", "")
                    or os.getenv("ACCOUNT_LABEL", "")
                    or "01 Main Account"
                ).strip()
                or "01 Main Account"
            ),
            bypass_guardian=bool(getattr(settings, "tai_demo_bypass_guardian", False)),
        )

    def require_enabled(self) -> None:
        if not self.enabled:
            raise TaiDemoRefused(
                "TAI_DEMO_EXPERIMENT requires BROKER_ENV=demo, TRADING_MODE=paper "
                "and LIVE_TRADING_ENABLED=false"
            )


@dataclass(frozen=True, slots=True)
class ClosedBar:
    """A closed 3-minute recorder bar delivered by the runtime feed."""

    at: datetime
    epic: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    timeframe_minutes: int = 3
    closed: bool = True
    market_open: bool = True
    in_break: bool = False
    volume: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if self.at.tzinfo is None or self.at.utcoffset() is None:
            raise ValueError("bar timestamp must be timezone-aware")
        if self.timeframe_minutes != 3:
            raise ValueError("Tai demo accepts only 3-minute bars")
        if not self.epic.strip() or any(
            not isinstance(value, Decimal) or not value.is_finite() or value <= 0
            for value in (self.open, self.high, self.low, self.close)
        ):
            raise ValueError("bar prices must be positive finite decimals")
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("bar high/low do not contain open/close")
        if not isinstance(self.volume, Decimal) or not self.volume.is_finite() or self.volume < 0:
            raise ValueError("bar volume must be a finite non-negative Decimal")


@dataclass(frozen=True, slots=True)
class TaiSignal:
    """The unchanged T-162 signal and structure stop, without a position size."""

    direction: Direction
    entry: Decimal
    stop: Decimal
    targets: tuple[Decimal, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.direction, Direction):
            raise ValueError("direction must be BUY or SELL")
        for name, value in (("entry", self.entry), ("stop", self.stop)):
            if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
                raise ValueError(f"{name} must be a positive finite Decimal")
        if self.direction is Direction.BUY and self.stop >= self.entry:
            raise ValueError("BUY structure stop must be below entry")
        if self.direction is Direction.SELL and self.stop <= self.entry:
            raise ValueError("SELL structure stop must be above entry")
        if any(
            not isinstance(value, Decimal) or not value.is_finite() or value <= 0
            for value in self.targets
        ):
            raise ValueError("targets must be positive finite decimals")
        if len(self.targets) > 3:
            raise ValueError("Tai demo supports at most three scale-out targets")

    def levels(self) -> tuple[Decimal, Decimal, Decimal]:
        """Return the 1R/2R/3R levels, filling absent levels deterministically."""
        risk = abs(self.entry - self.stop)
        defaults = (
            self.entry + risk if self.direction is Direction.BUY else self.entry - risk,
            self.entry + risk * 2 if self.direction is Direction.BUY else self.entry - risk * 2,
            self.entry + risk * 3 if self.direction is Direction.BUY else self.entry - risk * 3,
        )
        levels = list(defaults)
        levels[: len(self.targets)] = self.targets
        for previous, current in zip(levels, levels[1:], strict=False):
            if self.direction is Direction.BUY and current <= previous:
                raise ValueError("BUY targets must increase")
            if self.direction is Direction.SELL and current >= previous:
                raise ValueError("SELL targets must decrease")
        return (levels[0], levels[1], levels[2])


@dataclass(frozen=True, slots=True)
class TaiInstrumentRules:
    """Broker sizing rules read from the instrument metadata before each entry."""

    min_size: Decimal
    size_step: Decimal
    value_per_point: Decimal | None = None
    tick_size: Decimal | None = None
    min_stop_distance: Decimal | None = None
    min_limit_distance: Decimal | None = None
    bid: Decimal | None = None
    ask: Decimal | None = None

    def __post_init__(self) -> None:
        for name in ("min_size", "size_step"):
            value = getattr(self, name)
            if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
                raise ValueError(f"{name} must be a positive finite Decimal")
        if self.value_per_point is not None and (
            not isinstance(self.value_per_point, Decimal)
            or not self.value_per_point.is_finite()
            or self.value_per_point <= 0
        ):
            raise ValueError("value_per_point must be a positive finite Decimal")
        for name in ("tick_size", "min_stop_distance", "min_limit_distance"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, Decimal) or not value.is_finite() or value <= 0
            ):
                raise ValueError(f"{name} must be a positive finite Decimal")
        for name in ("bid", "ask"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, Decimal) or not value.is_finite() or value <= 0
            ):
                raise ValueError(f"{name} must be a positive finite Decimal")
        if self.bid is not None and self.ask is not None and self.ask < self.bid:
            raise ValueError("ask must not be below bid")


@dataclass(frozen=True, slots=True)
class DemoOutcome:
    """Secret-free result of one bar decision."""

    action: str
    reason: str
    cycle_id: str
    label: str = EXPERIMENT_LABEL


class Control(Protocol):
    def read(self) -> ControlMode: ...


class PositionGateway(Protocol):
    def get_positions(self) -> Sequence[Position]: ...

    def modify_position(
        self, deal_id: str, *, stop_level: Decimal, profit_level: Decimal | None = None
    ) -> str: ...

    def close_position(self, deal_id: str) -> str: ...


class OrderManager(Protocol):
    def submit(self, cycle_id: str, order: OrderRequest) -> object | None: ...

    def submit_legs(
        self,
        cycle_id: str,
        orders: Sequence[OrderRequest],
        *,
        total_size: Decimal,
        target_levels: tuple[Decimal, Decimal, Decimal],
        relaxed: bool = False,
    ) -> Sequence[object] | None: ...


SignalProvider = Callable[[ClosedBar], TaiSignal | None]
OrderFactory = Callable[..., OrderRequest]
BalanceProvider = Callable[[], Decimal]
InstrumentRulesProvider = Callable[[str], TaiInstrumentRules]
Journal = Callable[[Mapping[str, object]], None]
Alert = Callable[[str], None]
ActivityProvider = Callable[[datetime, datetime], Sequence[Mapping[str, object]]]

_BROKER_CLOSE_RETRY_INTERVAL = timedelta(seconds=5)
_BROKER_CLOSE_LOOKBACK = timedelta(minutes=5)
_BROKER_CLOSE_TIMEOUT = timedelta(seconds=120)


@dataclass(slots=True)
class _ManagedPosition:
    epic: str
    entry: Decimal
    risk: Decimal
    direction: Direction
    targets: tuple[Decimal, Decimal, Decimal]
    original_size: Decimal
    size_step: Decimal | None = None
    tick_size: Decimal | None = None
    one_r_value: Decimal | None = None
    hit: set[int] = field(default_factory=set)
    # Do not blindly retry a failed broker-side scale-out: Capital.com can
    # create a stray opposite position before reporting that it did not net.
    blocked_exits: set[int] = field(default_factory=set)
    entry_stop_moved: bool = False
    # A break-even update can be temporarily illegal when price has retraced
    # through the entry or the broker's minimum stop distance is wider than the
    # requested buffer.  Keep the original protective stop and re-check on a
    # later bar without sending the same invalid request repeatedly.
    entry_stop_blocked: bool = False
    # Count protective-stop attempts so a deferred break-even update can be
    # correlated with the later closed-bar retry in the structured journal.
    entry_stop_attempts: int = 0
    shadow: bool = False
    remaining_size: Decimal | None = None
    leg_target: int | None = None
    # A broker-side disappearance is not enough to infer TP1. Keep leg 1 in
    # managed state until the broker activity feed identifies the close reason.
    broker_closed_pending: bool = False
    broker_closed_at: datetime | None = None
    broker_close_attempts: int = 0
    # Read-only per-trade context retained with every lifecycle event.  This is
    # deliberately additive: it is used for the loss autopsy and never feeds
    # sizing, gates, pauses, or broker requests.
    retention: dict[str, object] = field(default_factory=dict)


@dataclass
class _EpicOutcomes:
    """In-memory per-epic outcome counters (reset at restart, never persisted)."""

    evaluated: int = 0
    no_signal: int = 0
    market_closed_or_break: int = 0
    stale_or_incomplete: int = 0
    refused: dict[str, int] = field(default_factory=dict)
    entry: int = 0
    exit: int = 0
    last_no_signal_gate: str | None = None


class TaiDemoRunner:
    """Run Tai signals through OrderManager and manage mockable exits.

    The runner owns no sizing, Guardian logic or broker client.  ``order_factory``
    is supplied by the composition layer after its normal risk sizing context is
    assembled.  This keeps the strategy unable to bypass the Risk Guardian.
    """

    def __init__(
        self,
        *,
        settings: TaiDemoSettings,
        order_manager: OrderManager,
        position_gateway: PositionGateway,
        signal_provider: SignalProvider,
        order_factory: OrderFactory,
        control: Control,
        balance_provider: BalanceProvider | None = None,
        instrument_rules_provider: InstrumentRulesProvider | None = None,
        dry_run: bool | None = None,
        journal: Journal | None = None,
        alert: Alert | None = None,
        managed_state: Mapping[str, _ManagedPosition] | None = None,
        state_path: Path | None = None,
        epic: str | None = None,
        market_open: Callable[[datetime], bool] | None = None,
        start_balance_store: StartBalanceStore | None = None,
        activity_provider: ActivityProvider | None = None,
        signal_observer: Callable[[TaiSignal, ClosedBar], None] | None = None,
    ) -> None:
        settings.require_enabled()
        self.settings = settings
        self._start_balances = start_balance_store
        self._activity_provider = activity_provider
        self._signal_observer = signal_observer
        self._orders = order_manager
        self._positions = position_gateway
        self._signal = signal_provider
        self._order_factory = order_factory
        self._control = control
        self._balance_provider = balance_provider
        self._rules_provider = instrument_rules_provider
        self._dry_run = settings.dry_run if dry_run is None else dry_run
        self._journal = journal or (lambda _event: None)
        self._alert = alert or (lambda message: LOGGER.info("tai demo: %s", message))
        self._state_path = state_path
        self._epic = epic
        # Production wires this to the broker market-hours callback. Tests may leave it unset
        # to exercise the runner in isolation without inventing broker state.
        self._market_open = market_open
        self._last_exit_at: datetime | None = None
        self._close_activity_queried_at: datetime | None = None
        self._close_activity_rows: tuple[Mapping[str, object], ...] = ()
        self._close_activity_fresh = False
        self._spread_alerted: set[tuple[str, str]] = set()
        # Last reminder per (epic, reason) for alerts stopped by a pause or kill.
        self._blocked_alerted_at: dict[tuple[str, str], float] = {}
        self._startup_blocked = False
        # A broker read can fail transiently during process startup. Keep that
        # failure fail-closed for the current cycle, but retry reconciliation on
        # the next bar so a recovered broker does not leave this runner latched
        # forever.
        self._startup_reconciliation_pending = False
        self._state_corrupt = False
        self._last_epic: str | None = epic
        self._lock = threading.RLock()
        # True when TradingView alerts, not the local signal port, open entries.
        self.external_signals_only = False
        self._last_bar: ClosedBar | None = None
        self._last_summary_hour: datetime | None = None
        self._outcomes: dict[str, _EpicOutcomes] = {}
        persisted_state = self._load_state()
        # Runtime composition may be retried after a dependency outage. Keep
        # Tai position bookkeeping across that retry so an open demo position
        # remains managed and cannot trigger a duplicate entry.
        self._managed = {
            deal_id: replace(state, hit=set(state.hit), blocked_exits=set(state.blocked_exits))
            for deal_id, state in {**persisted_state, **(managed_state or {})}.items()
        }
        if self._epic is None and self._managed:
            self._epic = next(iter(self._managed.values())).epic
        restore_exit = getattr(self._signal, "restore_exit", None)
        if callable(restore_exit):
            restore_exit(self._last_exit_at)
        self._reconcile_startup()

    def snapshot_state(self) -> dict[str, _ManagedPosition]:
        """Return detached state for an in-process runtime composition retry."""
        return {
            deal_id: replace(state, hit=set(state.hit), blocked_exits=set(state.blocked_exits))
            for deal_id, state in self._managed.items()
        }

    def _note_broker_activity(self) -> None:
        """Invalidate the order manager's fresh broker snapshot.

        Exit and protective-stop operations are issued by this runner rather
        than by ``OrderManager``.  Notify it before every attempt so a failed
        or ambiguous broker response is treated as activity too.
        """

        note = getattr(self._orders, "note_broker_activity", None)
        if callable(note):
            note()

    def _broker_position_snapshot(
        self,
        cycle_id: str,
        deal_id: str,
        phase: str,
        *,
        position: Position | None = None,
        requested_stop: Decimal | None = None,
        close_reason: str | None = None,
        closed_size: Decimal | None = None,
    ) -> None:
        """Persist a sanitized, deal-linked broker truth snapshot.

        Lifecycle notifications used to contain only an aggregate requested stop.  That
        made it impossible to prove which stop Capital.com actually held for each leg.
        Entry receipts are already broker-confirmed; stop moves and close confirmations
        perform one bounded read and record an explicit absent/error state rather than
        inferring a value.  This is audit-only and never feeds sizing or execution gates.
        """
        live = position
        error: str | None = None
        if live is None:
            try:
                live = next(
                    (item for item in self._positions.get_positions() if item.deal_id == deal_id),
                    None,
                )
            except Exception as exc:  # noqa: BLE001 - retain the evidence gap explicitly
                error = type(exc).__name__
        details: dict[str, object] = {
            "deal_id": deal_id,
            "snapshot_phase": phase,
            "broker_present": live is not None if error is None else None,
            "requested_stop": str(requested_stop) if requested_stop is not None else None,
            "broker_epic": live.epic if live is not None else None,
            "broker_direction": live.direction.value if live is not None else None,
            "broker_size": str(live.size) if live is not None else None,
            "broker_level": str(live.level) if live is not None else None,
            "broker_stop_level": (
                str(live.stop_level) if live is not None and live.stop_level is not None else None
            ),
            "broker_profit_level": (
                str(live.profit_level)
                if live is not None and live.profit_level is not None
                else None
            ),
            "close_reason": close_reason,
            "closed_size": str(closed_size) if closed_size is not None else None,
            "snapshot_error": error,
        }
        self._journal_event(cycle_id, "broker_position_snapshot", **details)

    def _load_state(self) -> dict[str, _ManagedPosition]:
        if self._state_path is None or not self._state_path.exists():
            return {}
        try:
            payload = json.loads(self._state_path.read_text(encoding="utf-8"))
            positions = payload.get("positions")
            if not isinstance(positions, dict):
                raise ValueError("positions must be an object")
            raw_exit = payload.get("last_exit_at")
            if raw_exit is not None:
                self._last_exit_at = datetime.fromisoformat(str(raw_exit))
            loaded: dict[str, _ManagedPosition] = {}
            for deal_id, raw in positions.items():
                if not isinstance(raw, dict) or not isinstance(deal_id, str) or not deal_id:
                    raise ValueError("invalid Tai position record")
                direction = Direction(str(raw["direction"]))
                targets = tuple(Decimal(str(value)) for value in raw["targets"])
                if len(targets) != 3:
                    raise ValueError("Tai position targets must contain three levels")
                loaded[deal_id] = _ManagedPosition(
                    epic=str(raw["epic"]),
                    entry=Decimal(str(raw["entry"])),
                    risk=Decimal(str(raw["risk"])),
                    direction=direction,
                    targets=(targets[0], targets[1], targets[2]),
                    original_size=Decimal(str(raw["original_size"])),
                    size_step=(
                        Decimal(str(raw["size_step"])) if raw.get("size_step") is not None else None
                    ),
                    tick_size=(
                        Decimal(str(raw["tick_size"])) if raw.get("tick_size") is not None else None
                    ),
                    one_r_value=(
                        Decimal(str(raw["one_r_value"]))
                        if raw.get("one_r_value") is not None
                        else None
                    ),
                    hit={int(index) for index in raw.get("hit", [])},
                    blocked_exits={int(index) for index in raw.get("blocked_exits", [])},
                    entry_stop_moved=bool(raw.get("entry_stop_moved", False)),
                    entry_stop_blocked=bool(raw.get("entry_stop_blocked", False)),
                    entry_stop_attempts=int(raw.get("entry_stop_attempts", 0)),
                    shadow=bool(raw.get("shadow", False)),
                    remaining_size=(
                        Decimal(str(raw["remaining_size"]))
                        if raw.get("remaining_size") is not None
                        else None
                    ),
                    leg_target=(
                        int(raw["leg_target"]) if raw.get("leg_target") is not None else None
                    ),
                    broker_closed_pending=bool(raw.get("broker_closed_pending", False)),
                    broker_closed_at=(
                        datetime.fromisoformat(str(raw["broker_closed_at"]))
                        if raw.get("broker_closed_at") is not None
                        else None
                    ),
                    broker_close_attempts=int(raw.get("broker_close_attempts", 0)),
                    retention=(
                        dict(raw["retention"]) if isinstance(raw.get("retention"), dict) else {}
                    ),
                )
            return loaded
        except (OSError, TypeError, ValueError, KeyError) as exc:
            self._startup_blocked = True
            self._state_corrupt = True
            self._journal_event("tai-startup", "state_corrupt", reason=type(exc).__name__)
            self._send_alert("Tai demo state is corrupt; entries are refused.")
            return {}

    def _reconcile_startup(self) -> None:
        if self._state_corrupt:
            return
        if self._dry_run:
            self._persist_state()
            self._startup_reconciliation_pending = False
            self._startup_blocked = False
            return
        try:
            positions = tuple(self._positions.get_positions())
        except Exception as exc:  # noqa: BLE001 - startup must fail closed
            self._startup_blocked = True
            self._startup_reconciliation_pending = True
            self._journal_event("tai-startup", "reconcile_failed", reason=type(exc).__name__)
            self._send_alert("Tai demo startup reconciliation failed; entries are refused.")
            return
        self._startup_reconciliation_pending = False
        unmanaged = False
        by_id = {position.deal_id: position for position in positions}
        for deal_id, state in tuple(self._managed.items()):
            if state.shadow:
                self._managed.pop(deal_id, None)
                continue
            position = by_id.get(deal_id)
            if position is None or position.epic != state.epic:
                if position is None and state.leg_target == 1:
                    state.broker_closed_pending = True
                    state.broker_closed_at = state.broker_closed_at or datetime.now(UTC)
                    self._journal_event(
                        "tai-startup",
                        "reconcile_close_reason_pending",
                        deal_id=deal_id,
                        reason="broker_close_reason_unknown",
                    )
                    continue
                self._managed.pop(deal_id, None)
                self._journal_event("tai-startup", "reconcile_closed", deal_id=deal_id)
        for position in positions:
            if (
                self._epic is not None
                and position.epic == self._epic
                and position.deal_id not in self._managed
            ):
                unmanaged = True
                self._startup_blocked = True
                self._journal_event(
                    "tai-startup",
                    "reconcile_unmanaged",
                    deal_id=position.deal_id,
                    epic=position.epic,
                )
                self._send_alert(
                    f"Tai demo found an unmanaged {position.epic} position; entries are refused."
                )
        # A successful broker read is enough to clear only a transient startup
        # failure. Unmanaged positions remain a deliberate hard block.
        if not unmanaged:
            self._startup_blocked = False
        self._persist_state()

    def _retry_startup_reconciliation(self) -> None:
        """Retry a startup broker read that failed before the service was ready."""
        if self._startup_reconciliation_pending:
            self._reconcile_startup()

    def _persist_state(self) -> None:
        if self._state_path is None or self._state_corrupt:
            return
        payload = {
            "version": 1,
            "last_exit_at": (
                self._last_exit_at.astimezone(UTC).isoformat() if self._last_exit_at else None
            ),
            "positions": {
                deal_id: {
                    "epic": state.epic,
                    "direction": state.direction.value,
                    "entry": str(state.entry),
                    "risk": str(state.risk),
                    "targets": [str(value) for value in state.targets],
                    "original_size": str(state.original_size),
                    "hit": sorted(state.hit),
                    "blocked_exits": sorted(state.blocked_exits),
                    "size_step": str(state.size_step) if state.size_step is not None else None,
                    "tick_size": str(state.tick_size) if state.tick_size is not None else None,
                    "one_r_value": (
                        str(state.one_r_value) if state.one_r_value is not None else None
                    ),
                    "entry_stop_moved": state.entry_stop_moved,
                    "entry_stop_blocked": state.entry_stop_blocked,
                    "entry_stop_attempts": state.entry_stop_attempts,
                    "shadow": state.shadow,
                    "remaining_size": (
                        str(state.remaining_size) if state.remaining_size is not None else None
                    ),
                    "leg_target": state.leg_target,
                    "broker_closed_pending": state.broker_closed_pending,
                    "broker_closed_at": (
                        state.broker_closed_at.isoformat()
                        if state.broker_closed_at is not None
                        else None
                    ),
                    "broker_close_attempts": state.broker_close_attempts,
                    "retention": state.retention,
                }
                for deal_id, state in self._managed.items()
            },
        }
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(
            prefix="tai-demo-", suffix=".json", dir=self._state_path.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self._state_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def on_bar(self, bar: ClosedBar) -> DemoOutcome:
        """Process exactly one closed 3m bar; never trade an incomplete bar."""
        with self._lock:
            return self._on_bar(bar)

    def _record_retention_bar(self, bar: ClosedBar) -> None:
        """Append only closed post-signal bars to each live retention path."""
        for state in self._managed.values():
            if state.epic != bar.epic or state.shadow:
                continue
            signal_bar = state.retention.get("signal_bar")
            signal_at = signal_bar.get("at") if isinstance(signal_bar, Mapping) else None
            if signal_at is None:
                continue
            try:
                signal_time = datetime.fromisoformat(str(signal_at).replace("Z", "+00:00"))
            except ValueError:
                continue
            if bar.at < signal_time:
                continue
            path = state.retention.setdefault("candle_path", [])
            if not isinstance(path, list):
                path = []
                state.retention["candle_path"] = path
            stamp = bar.at.astimezone(UTC).isoformat()
            if any(isinstance(item, Mapping) and item.get("at") == stamp for item in path):
                continue
            path.append(
                {
                    "at": stamp,
                    "open": str(bar.open),
                    "high": str(bar.high),
                    "low": str(bar.low),
                    "close": str(bar.close),
                    "volume": str(bar.volume) if bar.volume is not None else None,
                    "closed": True,
                }
            )

    def _on_bar(self, bar: ClosedBar) -> DemoOutcome:
        self._last_epic = bar.epic
        self._last_bar = bar
        cycle_id = f"tai-demo-{bar.at.astimezone(UTC).strftime('%Y%m%dT%H%M%S')}-{bar.epic}"
        if not bar.closed:
            return self._outcome(cycle_id, "NO_TRADE", "bar_not_closed")
        self._record_retention_bar(bar)
        mode = self._control.read()
        if mode is ControlMode.KILL:
            self._flatten(cycle_id)
            return self._outcome(cycle_id, "NO_TRADE", "kill_switch_active")
        if mode is not ControlMode.RUN:
            return self._outcome(cycle_id, "NO_TRADE", "execution_paused")
        self._manage_exits(bar, cycle_id)
        if not bar.market_open or bar.in_break:
            return self._outcome(cycle_id, "NO_TRADE", "market_closed_or_blackout")

        positions = (
            tuple(
                position
                for position in self._positions.get_positions()
                if position.epic == bar.epic
            )
            if not self._dry_run
            else ()
        )
        if (
            positions
            or (self._dry_run and any(state.epic == bar.epic for state in self._managed.values()))
            or any(not state.shadow and state.epic == bar.epic for state in self._managed.values())
        ):
            self._journal_event(cycle_id, "position_open", epic=bar.epic)
            return self._outcome(cycle_id, "NO_TRADE", "one_position_rule")
        self._retry_startup_reconciliation()
        if self._startup_blocked:
            return self._outcome(cycle_id, "REJECTED", "startup_reconciliation_failed")
        if self.external_signals_only:
            # TradingView already made the entry decision.  Keep the provider's
            # ATR/structure state current, but do not rebuild the full local Tai
            # feature matrix over the entire lake on every 3-minute bar.
            update_only = getattr(self._signal, "update_only", None)
            if callable(update_only):
                update_only(bar)
            return self._outcome(cycle_id, "NO_TRADE", "awaiting_tradingview_alert")
        signal = self._signal(bar)
        if signal is None:
            return self._outcome(cycle_id, "NO_TRADE", "no_signal")
        if self._signal_observer is not None:
            try:
                self._signal_observer(signal, bar)
            except Exception:  # noqa: BLE001 - shadow comparison never affects trading
                LOGGER.warning("T-336 shadow signal observer failed", exc_info=True)
        return self._attempt_entry(signal, bar.epic, cycle_id)

    def on_external_signal(
        self,
        direction: Direction,
        source: str = "tradingview",
        reference_price: Decimal | None = None,
        entry_price: Decimal | None = None,
        stop_price: Decimal | None = None,
        target_prices: Sequence[Decimal] | None = None,
        alert_received_at: float | None = None,
        parse_ms: float | None = None,
        htf_snapshot: Mapping[str, object] | None = None,
        market_context: Mapping[str, object] | None = None,
    ) -> DemoOutcome:
        """Enter on a signal produced outside this process (the owner's TradingView alert).

        The entry follows the same path as a local signal: spread guard, order factory,
        Guardian approval, OrderManager.  Only the decision that a signal exists is external.
        """
        handler_started = time.monotonic()
        with self._lock:
            lock_acquired = time.monotonic()
            epic = self._epic or self._last_epic
            now = datetime.now(UTC)
            cycle_id = f"tai-tv-{now.strftime('%Y%m%dT%H%M%S')}-{epic}"
            retained_market_context = (
                dict(market_context)
                if isinstance(market_context, Mapping)
                else build_market_context(htf_snapshot=htf_snapshot)
            )
            if epic is None:
                return self._outcome(cycle_id, "REJECTED", "no_epic_yet")
            start_reconcile = getattr(self._orders, "start_entry_reconcile", None)
            if callable(start_reconcile):
                start_reconcile(cycle_id)
            mode = self._control.read()
            if mode is ControlMode.KILL:
                self._flatten(cycle_id)
                self._report_blocked_signal(cycle_id, epic, source, direction, killed=True)
                return self._outcome(cycle_id, "NO_TRADE", "kill_switch_active")
            if mode is not ControlMode.RUN:
                self._report_blocked_signal(cycle_id, epic, source, direction, killed=False)
                return self._outcome(cycle_id, "NO_TRADE", "execution_paused")
            self._blocked_alerted_at.clear()
            # TradingView decides whether an entry exists, but the broker market-hours gate still
            # applies. The callback is fed by Capital.com's schedule and fails closed when the
            # schedule is unavailable; it is checked before replacing an open trade.
            if self._market_open is not None:
                try:
                    market_open = bool(self._market_open(now))
                except Exception:  # noqa: BLE001 - unknown hours must not permit an entry
                    market_open = False
                if not market_open:
                    self._journal_event(
                        cycle_id,
                        "external_signal_blocked",
                        epic=epic,
                        source=source,
                        direction=direction.value,
                        reason="market_closed_or_in_break",
                    )
                    self._send_alert(
                        refusal_text(
                            epic,
                            direction.value,
                            "market_closed_or_in_break",
                            self._riyadh_time(),
                        )
                    )
                    return self._outcome(cycle_id, "REJECTED", "market_closed_or_in_break")
                retained_market_context = enrich_market_context(
                    retained_market_context,
                    session={
                        "timezone": "UTC",
                        "epic": epic,
                        "alert_received_at": now.isoformat(),
                        "market_open": market_open,
                        "expected_open": market_open,
                        "market_status_source": "runner_market_open_callback",
                    },
                )
            else:
                retained_market_context = enrich_market_context(
                    retained_market_context,
                    session={
                        "timezone": "UTC",
                        "epic": epic,
                        "alert_received_at": now.isoformat(),
                    },
                )
            # Retain the already-closed recorder bar's volume when the alert did
            # not carry one.  This is observational only; it is never consumed by
            # sizing, Guardian, gates, or order submission.
            if not self._context_section_has_data(retained_market_context, "volume"):
                retained_market_context = enrich_market_context(
                    retained_market_context,
                    volume=self._last_bar_volume_context(epic, now),
                )
            positions_started = time.monotonic()
            positions = None if self._dry_run else tuple(self._positions.get_positions())
            if self._has_open_position(epic, direction, positions):
                self._journal_event(
                    cycle_id,
                    "duplicate_external_signal",
                    epic=epic,
                    source=source,
                    direction=direction.value,
                )
                return self._outcome(cycle_id, "NO_TRADE", "duplicate_open_signal")
            if not self._close_for_new_signal(epic, cycle_id, source, positions):
                return self._outcome(cycle_id, "REJECTED", "close_before_entry_failed")
            self._retry_startup_reconciliation()
            if self._startup_blocked:
                return self._outcome(cycle_id, "REJECTED", "startup_reconciliation_failed")
            self._journal_event(
                cycle_id,
                "external_signal",
                epic=epic,
                source=source,
                direction=direction.value,
                market_context=retained_market_context,
                htf_snapshot=dict(htf_snapshot) if isinstance(htf_snapshot, Mapping) else None,
            )
            rules_started = time.monotonic()

            def log_handling() -> None:
                LOGGER.info(
                    "tradingview handling timing cycle_id=%s lock_ms=%.1f market_check_ms=%.1f "
                    "positions_and_journal_ms=%.1f rules_ms=%.1f",
                    cycle_id,
                    (lock_acquired - handler_started) * 1000,
                    (positions_started - lock_acquired) * 1000,
                    (rules_started - positions_started) * 1000,
                    (time.monotonic() - rules_started) * 1000,
                )

            snapshot = getattr(self._rules_provider, "snapshot", None)
            if callable(snapshot):
                with snapshot(epic) as rules:
                    log_handling()
                    return self._build_external_entry(
                        direction,
                        reference_price,
                        entry_price,
                        stop_price,
                        target_prices,
                        epic,
                        cycle_id,
                        rules,
                        alert_received_at,
                        parse_ms,
                        htf_snapshot,
                        retained_market_context,
                    )
            rules = self._rules_provider(epic) if self._rules_provider is not None else None
            log_handling()
            return self._build_external_entry(
                direction,
                reference_price,
                entry_price,
                stop_price,
                target_prices,
                epic,
                cycle_id,
                rules,
                alert_received_at,
                parse_ms,
                htf_snapshot,
                retained_market_context,
            )

    def _build_external_entry(
        self,
        direction: Direction,
        reference_price: Decimal | None,
        entry_price: Decimal | None,
        stop_price: Decimal | None,
        target_prices: Sequence[Decimal] | None,
        epic: str,
        cycle_id: str,
        rules: TaiInstrumentRules | None,
        alert_received_at: float | None,
        parse_ms: float | None = None,
        htf_snapshot: Mapping[str, object] | None = None,
        market_context: Mapping[str, object] | None = None,
    ) -> DemoOutcome:
        """Build and submit one external entry using one rules snapshot."""
        try:
            build = getattr(self._signal, "external_signal", None)
            if rules is None or not callable(build):
                raise TaiDemoRefused("external signals need broker rules and a signal builder")
            signal = (
                build(
                    direction,
                    rules,
                    reference=reference_price,
                    entry=entry_price,
                    stop=stop_price,
                    targets=tuple(target_prices or ()),
                )
                if entry_price is not None or stop_price is not None or target_prices
                else (
                    build(direction, rules, reference=reference_price)
                    if reference_price is not None
                    else build(direction, rules)
                )
            )
        except (TaiDemoRefused, ValueError) as exc:
            self._journal_event(cycle_id, "order_refused", epic=epic, reason=str(exc))
            self._send_alert(refusal_text(epic, direction.value, str(exc), self._riyadh_time()))
            return self._outcome(cycle_id, "REJECTED", "external_signal_unusable")
        spread_slippage: dict[str, object] = {
            "accepted_entry": signal.entry,
            "quote_source": "broker_rules",
        }
        if rules.bid is not None and rules.ask is not None:
            spread_slippage.update(
                {
                    "bid": rules.bid,
                    "ask": rules.ask,
                    "mid": (rules.bid + rules.ask) / Decimal("2"),
                    "spread_points": rules.ask - rules.bid,
                }
            )
        if rules.tick_size is not None:
            spread_slippage["tick_size"] = rules.tick_size
        if reference_price is not None:
            spread_slippage["reference_price"] = reference_price
            spread_slippage["signed_slippage_points"] = (
                signal.entry - reference_price
                if direction is Direction.BUY
                else reference_price - signal.entry
            )
        if market_context is not None:
            market_context = enrich_market_context(
                market_context,
                spread_slippage=spread_slippage,
            )
        # Reuse the broker rules fetched to build the external signal.  Refreshing
        # the same market details again inside _attempt_entry adds avoidable
        # Capital.com GETs to every TradingView entry.
        return self._attempt_entry(
            signal,
            epic,
            cycle_id,
            external=True,
            rules=rules,
            alert_received_at=alert_received_at,
            parse_ms=parse_ms,
            htf_snapshot=htf_snapshot,
            market_context=market_context,
        )

    def _has_open_position(
        self,
        epic: str,
        direction: Direction,
        positions: Sequence[Position] | None = None,
    ) -> bool:
        """Return whether this instrument already has exposure in this direction."""
        if self._dry_run:
            return any(
                state.shadow and state.epic == epic and state.direction is direction
                for state in self._managed.values()
            )
        current = positions if positions is not None else self._positions.get_positions()
        return any(
            position.epic == epic and position.direction is direction for position in current
        )  # noqa: E501

    def _close_for_new_signal(
        self,
        epic: str,
        cycle_id: str,
        source: str,
        positions: Sequence[Position] | None = None,
    ) -> bool:
        """A new owner signal replaces the open trade on that instrument."""
        if self._dry_run:
            for deal_id, state in tuple(self._managed.items()):
                if state.shadow and state.epic == epic:
                    self._managed.pop(deal_id, None)
            self._persist_state()
            return True
        current = positions if positions is not None else self._positions.get_positions()
        for position in tuple(p for p in current if p.epic == epic):
            tracked = self._managed.get(position.deal_id)
            retention = dict(tracked.retention) if tracked is not None else None
            self._broker_position_snapshot(
                cycle_id,
                position.deal_id,
                "close_request",
                position=position,
                close_reason="replaced_by_new_signal",
                closed_size=position.size,
            )
            try:
                self._note_broker_activity()
                self._positions.close_position(position.deal_id)
            except Exception as exc:  # noqa: BLE001 - never open a second trade on top of it
                self._exit_failed(position.deal_id, "close_failed", exc, cycle_id)
                self._send_alert(f"{source} signal: could not close the open {epic} trade first")
                return False
            finally:
                self._note_broker_activity()
            self._broker_position_snapshot(
                cycle_id,
                position.deal_id,
                "close_confirmed",
                close_reason="replaced_by_new_signal",
                closed_size=position.size,
            )
            self._managed.pop(position.deal_id, None)
            note_exit = getattr(self._signal, "note_exit", None)
            if callable(note_exit):
                note_exit(datetime.now(UTC))
            self._journal_event(
                cycle_id,
                "closed_for_new_signal",
                deal_id=position.deal_id,
                source=source,
                **({"trade_retention": retention} if retention else {}),
            )
            self._send_alert(
                f"CLOSED {epic} (replaced)\n"
                f"Time: {self._riyadh_time()}\n"
                "\n"
                f"Reason: a new {source} signal arrived while the trade was open."
            )
        self._persist_state()
        return True

    def _attempt_entry(
        self,
        signal: TaiSignal,
        epic: str,
        cycle_id: str,
        *,
        external: bool = False,
        retried: bool = False,
        rules: TaiInstrumentRules | None = None,
        alert_received_at: float | None = None,
        parse_ms: float | None = None,
        requested_size_override: Decimal | None = None,
        htf_snapshot: Mapping[str, object] | None = None,
        market_context: Mapping[str, object] | None = None,
    ) -> DemoOutcome:
        attempt_started = time.monotonic()
        try:
            if rules is None and self._rules_provider is not None:
                rules = self._rules_provider(epic)
            refusal = None if external else self._spread_refusal(signal, rules)
            if refusal is not None:
                reason, details = refusal
                self._journal_event(
                    cycle_id,
                    "order_refused",
                    epic=epic,
                    reason=reason,
                    **details,
                )
                alert_key = (epic, reason)
                if alert_key not in self._spread_alerted:
                    self._spread_alerted.add(alert_key)
                    self._send_alert(
                        refusal_text(epic, signal.direction.value, reason, self._riyadh_time())
                    )
                return self._outcome(cycle_id, "REJECTED", reason)
            requested_size = (
                requested_size_override
                if requested_size_override is not None
                else self._requested_size(rules)
            )
            order = self._build_order(signal, cycle_id, requested_size)
        except (TaiDemoRefused, ValueError) as exc:
            LOGGER.warning(
                "tai demo order refused epic=%s cycle_id=%s reason=%s",
                epic,
                cycle_id,
                str(exc),
            )
            self._journal_event(cycle_id, "order_refused", epic=epic, reason=str(exc))
            return self._outcome(cycle_id, "REJECTED", "order_rules_unavailable")
        if requested_size is not None and order.size != requested_size:
            order = replace(order, size=requested_size)
        timing_start = alert_received_at if alert_received_at is not None else attempt_started
        sizing_done = time.monotonic()
        allows_price_rounding = bool(getattr(self._order_factory, "allows_price_rounding", False))
        if (
            order.client_order_id != cycle_id
            or order.epic != epic
            or order.reference_price != signal.entry
            or (
                not allows_price_rounding
                and (order.stop_level != signal.stop or order.profit_level != signal.levels()[2])
            )
        ):
            self._journal_event(cycle_id, "order_refused", reason="order_factory_mismatch")
            return self._outcome(cycle_id, "REJECTED", "order_factory_mismatch")
        if self._dry_run:
            if self.settings.three_legs:
                leg_sizes = self._split_leg_sizes(order.size, rules)
                one_r = (
                    abs(signal.entry - signal.stop) * order.size * rules.value_per_point
                    if rules is not None and rules.value_per_point is not None
                    else None
                )
                for index, leg_size in enumerate(leg_sizes, start=1):
                    deal_id = f"shadow:{cycle_id}:leg{index}"
                    self._managed[deal_id] = _ManagedPosition(
                        epic=epic,
                        entry=signal.entry,
                        risk=abs(signal.entry - signal.stop),
                        direction=signal.direction,
                        targets=signal.levels(),
                        original_size=leg_size,
                        size_step=rules.size_step if rules is not None else None,
                        tick_size=rules.tick_size if rules is not None else None,
                        one_r_value=one_r,
                        shadow=True,
                        remaining_size=leg_size,
                        leg_target=index,
                        retention=self._retention_context(
                            signal,
                            cycle_id,
                            fill=signal.entry,
                            size=leg_size,
                            leg=index,
                            htf_snapshot=htf_snapshot,
                            market_context=market_context,
                        ),
                    )
                self._persist_state()
                self._journal_event(
                    cycle_id,
                    "dry_run_would_submit_three_legs",
                    epic=epic,
                    sizes=tuple(str(size) for size in leg_sizes),
                    targets=tuple(str(target) for target in signal.levels()),
                )
                self._send_alert(
                    self._entry_text(epic, signal, order.size, signal.entry, one_r)
                    + "\nThree legs: 40% / 30% / 30% ("
                    + self.settings.three_leg_approval_text
                    + ")."
                )
                return self._outcome(cycle_id, "DRY_RUN", "three_leg_order_would_submit")
            shadow_id = f"shadow:{cycle_id}"
            self._managed[shadow_id] = _ManagedPosition(
                epic=epic,
                entry=signal.entry,
                risk=abs(signal.entry - signal.stop),
                direction=signal.direction,
                targets=signal.levels(),
                original_size=order.size,
                size_step=rules.size_step if rules is not None else None,
                tick_size=rules.tick_size if rules is not None else None,
                one_r_value=(
                    abs(signal.entry - signal.stop) * order.size * rules.value_per_point
                    if rules is not None and rules.value_per_point is not None
                    else None
                ),
                shadow=True,
                remaining_size=order.size,
                retention=self._retention_context(
                    signal,
                    cycle_id,
                    fill=signal.entry,
                    size=order.size,
                    htf_snapshot=htf_snapshot,
                    market_context=market_context,
                ),
            )
            self._persist_state()
            self._journal_event(
                cycle_id,
                "dry_run_would_submit",
                epic=epic,
                direction=order.direction.value,
                size=order.size,
                stop_level=order.stop_level,
                profit_level=order.profit_level,
            )
            self._send_alert(
                self._entry_text(
                    epic,
                    signal,
                    order.size,
                    signal.entry,
                    self._managed[shadow_id].one_r_value,
                )
            )
            return self._outcome(cycle_id, "DRY_RUN", "order_would_submit")
        try:
            submit_relaxed = getattr(self._orders, "submit_relaxed", None)
            submit_legs = getattr(self._orders, "submit_legs", None)
            if self.settings.three_legs and not callable(submit_legs):
                raise ExecutionPaused("three-leg execution is unavailable")
            if self.settings.three_legs and callable(submit_legs):
                leg_sizes = self._split_leg_sizes(order.size, rules)
                leg_orders = tuple(
                    replace(
                        order,
                        client_order_id=bounded_leg_cycle_id(cycle_id, index),
                        size=size,
                        profit_level=target,
                    )
                    for index, (size, target) in enumerate(
                        zip(leg_sizes, signal.levels(), strict=True), start=1
                    )
                )
                if alert_received_at is not None:
                    LOGGER.info(
                        "tradingview alert_to_order_ms=%.1f cycle_id=%s phase=submit_call",
                        max(0.0, (time.monotonic() - alert_received_at) * 1000),
                        cycle_id,
                    )
                set_alert_time = getattr(self._orders, "set_alert_received_at", None)
                if callable(set_alert_time) and alert_received_at is not None:
                    set_alert_time(cycle_id, alert_received_at)
                submit_started = time.monotonic()
                receipts = submit_legs(
                    cycle_id,
                    leg_orders,
                    total_size=order.size,
                    target_levels=signal.levels(),
                    size_step=rules.size_step if rules is not None else None,
                    relaxed=external,
                )
                submit_done = time.monotonic()
                if receipts is None or len(receipts) != 3 or not any(receipts):
                    raise ExecutionPaused("three-leg submission returned an incomplete receipt")
                LOGGER.info(
                    "tradingview order_submit_ms=%.1f cycle_id=%s legs=%s",
                    (submit_done - submit_started) * 1000,
                    cycle_id,
                    len(receipts),
                )
                return self._record_three_leg_entry(
                    signal,
                    epic,
                    cycle_id,
                    receipts,
                    leg_orders,
                    rules,
                    timing_start=timing_start,
                    attempt_started=attempt_started,
                    sizing_done=sizing_done,
                    submit_started=submit_started,
                    submit_done=submit_done,
                    parse_ms=parse_ms,
                    htf_snapshot=htf_snapshot,
                    market_context=market_context,
                )
            set_alert_time = getattr(self._orders, "set_alert_received_at", None)
            if callable(set_alert_time) and alert_received_at is not None:
                set_alert_time(cycle_id, alert_received_at)
            submit_started = time.monotonic()
            if external and callable(submit_relaxed):
                if alert_received_at is not None:
                    LOGGER.info(
                        "tradingview alert_to_order_ms=%.1f cycle_id=%s phase=submit_call",
                        max(0.0, (time.monotonic() - alert_received_at) * 1000),
                        cycle_id,
                    )
                receipt = submit_relaxed(cycle_id, order)
            else:
                if alert_received_at is not None:
                    LOGGER.info(
                        "tradingview alert_to_order_ms=%.1f cycle_id=%s phase=submit_call",
                        max(0.0, (time.monotonic() - alert_received_at) * 1000),
                        cycle_id,
                    )
                receipt = self._orders.submit(cycle_id, order)
            submit_done = time.monotonic()
        except ExecutionPaused as exc:
            reason = str(exc) or "execution_paused"
            # The broker's own refusal arrives the same way; say so instead of blaming the guard.
            label = "broker_refused" if "broker refused" in reason.lower() else "guardian_veto"
            retry, clamp_skip_reason = (
                (None, None)
                if retried
                else self._signal_at_broker_minimum(signal, reason, rules, epic=epic)
            )
            if retry is not None:
                # The broker named the stop it will accept.  Try once more at that stop, through
                # the same sizing and Risk Guardian path, instead of dropping the owner's signal.
                LOGGER.info(
                    "stop clamped from %s to %s cycle_id=%s",
                    signal.stop,
                    retry.stop,
                    cycle_id,
                )
                self._journal_event(
                    cycle_id,
                    "order_retry",
                    epic=epic,
                    reason=reason,
                    old_stop=signal.stop,
                    new_stop=retry.stop,
                    stop_clamped_from=signal.stop,
                    stop_clamped_to=retry.stop,
                )
                return self._attempt_entry(
                    retry,
                    epic,
                    f"{cycle_id}-retry",
                    external=external,
                    retried=True,
                    rules=rules,
                    alert_received_at=alert_received_at,
                    parse_ms=parse_ms,
                    requested_size_override=order.size,
                    htf_snapshot=htf_snapshot,
                    market_context=market_context,
                )
            if clamp_skip_reason:
                reason = f"{reason}; {clamp_skip_reason}"
            self._journal_event(cycle_id, label, epic=epic, reason=reason)
            self._send_alert(
                refusal_text(epic, signal.direction.value, reason, self._riyadh_time())
            )
            return self._outcome(cycle_id, "REJECTED", label)
        if receipt is None:
            self._journal_event(
                cycle_id, "guardian_veto", epic=epic, reason="no_receipt_from_order_manager"
            )
            return self._outcome(cycle_id, "REJECTED", "guardian_veto")
        position = getattr(receipt, "position", None)
        if not isinstance(position, Position):
            self._journal_event(cycle_id, "order_refused", reason="receipt_missing_position")
            return self._outcome(cycle_id, "REJECTED", "receipt_missing_position")
        risk = abs(signal.entry - signal.stop)
        self._managed[position.deal_id] = _ManagedPosition(
            epic=epic,
            entry=signal.entry,
            risk=risk,
            direction=signal.direction,
            targets=signal.levels(),
            original_size=position.size,
            size_step=rules.size_step if rules is not None else None,
            tick_size=rules.tick_size if rules is not None else None,
            one_r_value=(
                abs(signal.entry - signal.stop) * position.size * rules.value_per_point
                if rules is not None and rules.value_per_point is not None
                else None
            ),
            retention=self._retention_context(
                signal,
                cycle_id,
                fill=position.level,
                size=position.size,
                htf_snapshot=htf_snapshot,
                market_context=market_context,
            ),
        )
        tp1, tp2, tp3 = signal.levels()
        self._journal_event(
            cycle_id,
            "entry",
            epic=epic,
            deal_id=position.deal_id,
            direction=signal.direction.value,
            size=position.size,
            entry_price=position.level,
            stop=signal.stop,
            tp1=tp1,
            tp2=tp2,
            tp3=tp3,
            one_r_value=self._managed[position.deal_id].one_r_value,
            trade_retention=self._managed[position.deal_id].retention,
        )
        self._broker_position_snapshot(
            cycle_id,
            position.deal_id,
            "entry",
            position=position,
            requested_stop=signal.stop,
        )
        self._persist_state()
        journal_done = time.monotonic()
        self._send_alert(
            self._entry_text(
                epic,
                signal,
                position.size,
                position.level,
                self._managed[position.deal_id].one_r_value,
                cycle_id=cycle_id,
                deal_ids=(position.deal_id,),
            )
        )
        self._log_stage_timing(
            cycle_id,
            timing_start=timing_start,
            attempt_started=attempt_started,
            sizing_done=sizing_done,
            submit_started=submit_started,
            submit_done=submit_done,
            journal_done=journal_done,
            parse_ms=parse_ms,
            legs=1,
        )
        return self._outcome(cycle_id, "SUBMITTED", "entry_submitted")

    @staticmethod
    def _split_leg_sizes(total: Decimal, rules: TaiInstrumentRules | None) -> tuple[Decimal, ...]:
        """Split a total into 40/30/30 while preserving broker step and total size."""
        step = rules.size_step if rules is not None else Decimal("0.001")
        minimum = rules.min_size if rules is not None else step
        first = (total * Decimal("0.40") / step).to_integral_value(rounding=ROUND_DOWN) * step
        second = (total * Decimal("0.30") / step).to_integral_value(rounding=ROUND_DOWN) * step
        last = total - first - second
        if first < minimum or second < minimum or last < minimum:
            raise ExecutionPaused("three-leg sizing is below the broker minimum")
        if any(
            size <= 0 or (size / step) != (size / step).to_integral_value()
            for size in (first, second, last)
        ):
            raise ExecutionPaused("three-leg sizing is not aligned to the broker step")
        return (first, second, last)

    @staticmethod
    def _log_stage_timing(
        cycle_id: str,
        *,
        timing_start: float,
        attempt_started: float,
        sizing_done: float,
        submit_started: float,
        submit_done: float,
        journal_done: float,
        parse_ms: float | None,
        legs: int,
    ) -> None:
        """Contiguous stages on one clock: they add up to total_ms. Telegram has just ended."""
        telegram_done = time.monotonic()
        LOGGER.info(
            "tradingview stage timing cycle_id=%s handling_ms=%.1f sizing_ms=%.1f "
            "pre_submit_ms=%.1f submit_call_ms=%.1f journal_ms=%.1f telegram_ms=%.1f "
            "total_ms=%.1f parse_ms=%.1f legs=%s",
            cycle_id,
            (attempt_started - timing_start) * 1000,
            (sizing_done - attempt_started) * 1000,
            (submit_started - sizing_done) * 1000,
            (submit_done - submit_started) * 1000,
            (journal_done - submit_done) * 1000,
            (telegram_done - journal_done) * 1000,
            (telegram_done - timing_start) * 1000,
            parse_ms or 0.0,
            legs,
        )

    def _record_three_leg_entry(
        self,
        signal: TaiSignal,
        epic: str,
        cycle_id: str,
        receipts: Sequence[object],
        orders: Sequence[OrderRequest],
        rules: TaiInstrumentRules | None,
        *,
        timing_start: float,
        attempt_started: float,
        sizing_done: float,
        submit_started: float,
        submit_done: float,
        parse_ms: float | None,
        htf_snapshot: Mapping[str, object] | None = None,
        market_context: Mapping[str, object] | None = None,
    ) -> DemoOutcome:
        """Track each independent leg without invoking the Guardian again."""
        positions: list[Position] = []
        missing_legs: list[int] = []
        for leg_index, (receipt, _order) in enumerate(zip(receipts, orders, strict=True), start=1):
            if receipt is None:
                missing_legs.append(leg_index)
                continue
            position = getattr(receipt, "position", None)
            if not isinstance(position, Position):
                raise ExecutionPaused("three-leg receipt missing position")
            positions.append(position)
            risk = abs(signal.entry - signal.stop)
            self._managed[position.deal_id] = _ManagedPosition(
                epic=epic,
                entry=signal.entry,
                risk=risk,
                direction=signal.direction,
                targets=signal.levels(),
                original_size=position.size,
                size_step=rules.size_step if rules is not None else None,
                tick_size=rules.tick_size if rules is not None else None,
                one_r_value=(
                    abs(signal.entry - signal.stop) * position.size * rules.value_per_point
                    if rules is not None and rules.value_per_point is not None
                    else None
                ),
                leg_target=leg_index,
                retention=self._retention_context(
                    signal,
                    cycle_id,
                    fill=position.level,
                    size=position.size,
                    leg=leg_index,
                    htf_snapshot=htf_snapshot,
                    market_context=market_context,
                ),
            )
            self._journal_event(
                bounded_leg_cycle_id(cycle_id, leg_index),
                "entry",
                epic=epic,
                deal_id=position.deal_id,
                direction=signal.direction.value,
                size=position.size,
                entry_price=position.level,
                stop=signal.stop,
                tp1=signal.levels()[0],
                tp2=signal.levels()[1],
                tp3=signal.levels()[2],
                leg=leg_index,
                fraction=("0.40" if leg_index == 1 else "0.30"),
                trade_retention=self._managed[position.deal_id].retention,
            )
            self._broker_position_snapshot(
                bounded_leg_cycle_id(cycle_id, leg_index),
                position.deal_id,
                "entry",
                position=position,
                requested_stop=signal.stop,
            )
        self._persist_state()
        journal_done = time.monotonic()
        filled_text = ",".join(str(index) for index in range(1, 4) if index not in missing_legs)
        missing_text = ",".join(str(index) for index in missing_legs)
        partial_suffix = (
            f"\nFilled legs: {filled_text}; missing legs: {missing_text}" if missing_legs else ""
        )
        self._send_alert(
            self._entry_text(
                epic,
                signal,
                sum(position.size for position in positions),
                positions[0].level,
                None,
                cycle_id=cycle_id,
                deal_ids=tuple(position.deal_id for position in positions),
            )
            + "\nThree legs: 40% / 30% / 30% ("
            + self.settings.three_leg_approval_text
            + ")."
            + partial_suffix
        )
        self._log_stage_timing(
            cycle_id,
            timing_start=timing_start,
            attempt_started=attempt_started,
            sizing_done=sizing_done,
            submit_started=submit_started,
            submit_done=submit_done,
            journal_done=journal_done,
            parse_ms=parse_ms,
            legs=len(positions),
        )
        return self._outcome(cycle_id, "SUBMITTED", "three_leg_entry_submitted")

    _BROKER_STOP_LIMIT = re.compile(
        r"error\.invalid\.stoploss\.(minvalue|maxvalue):\s*(-?\d+(?:\.\d+)?)"
    )

    def _signal_at_broker_minimum(
        self,
        signal: TaiSignal,
        reason: str,
        rules: TaiInstrumentRules | None,
        *,
        epic: str | None = None,
    ) -> tuple[TaiSignal | None, str | None]:
        """Rebuild the signal with the stop the broker just asked for, or None.

        Capital.com answers a too-close stop with the limit it wants (``minvalue`` for a SELL,
        ``maxvalue`` for a BUY).  The new stop sits one tick beyond that limit, on a tick, and is
        refused here if it would more than double the structure distance.
        """
        found = self._BROKER_STOP_LIMIT.search(reason)
        if found is None:
            return None, None
        sell = signal.direction is Direction.SELL
        if (found.group(1) == "minvalue") != sell:
            return None, None
        limit = Decimal(found.group(2))
        tick = rules.tick_size if rules is not None and rules.tick_size else None
        if tick is None or tick <= 0:
            return None, "broker tick size unavailable for stop clamp"

        # Capital.com reports a quote-derived stop limit in the refusal body.  That
        # limit can be stale by the time the single bounded retry is sent (the
        # 07:30Z US100 retry was rejected with a newer, stricter maxvalue).  Refresh
        # the instrument quote once and only tighten the reported limit: a refresh
        # can never move a BUY stop higher or a SELL stop lower, and a missing or
        # failing provider preserves the original behaviour.
        if epic is not None and self._rules_provider is not None:
            try:
                refreshed = self._rules_provider(epic)
            except Exception:  # noqa: BLE001 - broker refusal remains bounded
                refreshed = None
            if isinstance(refreshed, TaiInstrumentRules):
                refreshed_tick = refreshed.tick_size
                refreshed_minimum = refreshed.min_stop_distance
                reference = refreshed.bid if not sell else refreshed.ask
                if (
                    refreshed_tick is not None
                    and refreshed_tick > 0
                    and refreshed_minimum is not None
                    and refreshed_minimum > 0
                    and reference is not None
                    and reference > 0
                ):
                    candidate = self._market_distance_stop(
                        signal.direction, reference, refreshed_minimum, refreshed_tick
                    )
                    if candidate is not None:
                        if sell and candidate > limit:
                            limit = candidate
                        elif not sell and candidate < limit:
                            limit = candidate
                        tick = refreshed_tick
        raw = limit + tick if sell else limit - tick
        mode = ROUND_CEILING if sell else ROUND_FLOOR
        stop = (raw / tick).to_integral_value(rounding=mode) * tick
        if (sell and stop <= signal.stop) or (not sell and stop >= signal.stop):
            return None, "structure stop is already on the broker-safe side"
        planned_distance = abs(signal.entry - signal.stop)
        clamped_distance = abs(signal.entry - stop)
        if planned_distance <= 0 or clamped_distance < planned_distance * Decimal("0.40"):
            return None, "stop clamp would reduce planned risk below 40 percent"
        reference = None
        minimum = rules.min_stop_distance if rules is not None else None
        if rules is not None:
            reference = rules.bid if not sell else rules.ask
        if minimum is not None and reference is not None and abs(reference - stop) < minimum:
            return None, "clamped stop remains inside the broker minimum distance"
        if clamped_distance > 2 * planned_distance:
            return None, "clamped stop would more than double planned risk"
        note = f"stop clamped from {signal.stop} to {stop} at the broker's minimum"
        try:
            return (
                replace(signal, stop=stop, note=f"{signal.note}; {note}" if signal.note else note),
                None,
            )
        except ValueError:
            return None, "clamped stop is invalid for the signal"

    def check_broker_closed(self) -> None:
        """Notice a trade the broker closed (stop, target, manual) without waiting for a bar."""
        with self._lock:
            if self._dry_run or not any(not state.shadow for state in self._managed.values()):
                return
            positions = tuple(self._positions.get_positions())
            now = datetime.now(UTC)
            cycle_id = f"tai-reconcile-{now.strftime('%Y%m%dT%H%M%S')}"
            activity_rows = self._close_activity_for_reconcile(positions, now)
            for epic in {state.epic for state in self._managed.values() if not state.shadow}:
                self._reconcile_closed(epic, positions, cycle_id, now, activity_rows)

    def _reconcile_closed(
        self,
        epic: str,
        positions: tuple[Position, ...],
        cycle_id: str,
        at: datetime,
        activity_rows: Sequence[Mapping[str, object]] | None = None,
    ) -> None:
        present_ids = {position.deal_id for position in positions}
        closed: list[_ManagedPosition] = []
        tp1_closed: list[_ManagedPosition] = []
        missing_leg_one = [
            tracked
            for deal_id, tracked in self._managed.items()
            if (
                not tracked.shadow
                and tracked.epic == epic
                and tracked.leg_target == 1
                and deal_id not in present_ids
            )
        ]
        if missing_leg_one and activity_rows is None:
            activity_rows = self._close_activity_for_reconcile(positions, at)
        for deal_id, tracked in tuple(self._managed.items()):
            if tracked.shadow or tracked.epic != epic:
                continue
            if deal_id in present_ids:
                if tracked.broker_closed_pending:
                    tracked.broker_closed_pending = False
                    tracked.broker_closed_at = None
                    tracked.broker_close_attempts = 0
                continue
            if tracked.leg_target == 1:
                # A missing position is not proof of TP1: it may be a stop or a
                # manual close. Keep the leg until the broker activity feed gives
                # explicit close-reason evidence, then retry on the next bar.
                take_profit = self._broker_close_was_take_profit(deal_id, activity_rows or ())
                if take_profit is None:
                    if tracked.broker_closed_pending and not self._close_activity_fresh:
                        continue
                    tracked.broker_closed_pending = True
                    tracked.broker_closed_at = tracked.broker_closed_at or at
                    tracked.broker_close_attempts += 1
                    expired = (
                        tracked.broker_closed_at is not None
                        and at - tracked.broker_closed_at >= _BROKER_CLOSE_TIMEOUT
                    )
                    if expired:
                        retention = dict(tracked.retention)
                        self._managed.pop(deal_id, None)
                        closed.append(tracked)
                        self._record_exit(epic)
                        self._journal_event(
                            cycle_id,
                            "reconcile_closed",
                            deal_id=deal_id,
                            reason="close_reason_unresolved",
                            attempts=tracked.broker_close_attempts,
                            **({"trade_retention": retention} if retention else {}),
                        )
                        self._send_alert(
                            f"Tai broker close reason unavailable for {epic} leg 1; "
                            "no break-even move was made."
                        )
                    else:
                        self._journal_event(
                            cycle_id,
                            "reconcile_close_reason_pending",
                            deal_id=deal_id,
                            reason="broker_close_reason_unknown",
                            attempts=tracked.broker_close_attempts,
                        )
                    continue
                retention = dict(tracked.retention)
                self._managed.pop(deal_id, None)
                closed.append(tracked)
                if take_profit:
                    tp1_closed.append(tracked)
                self._journal_event(
                    cycle_id,
                    "reconcile_closed",
                    deal_id=deal_id,
                    reason="broker_take_profit" if take_profit else "broker_closed",
                    **({"trade_retention": retention} if retention else {}),
                )
                self._record_exit(epic)
                continue
            retention = dict(tracked.retention)
            self._managed.pop(deal_id, None)
            closed.append(tracked)
            self._journal_event(
                cycle_id,
                "reconcile_closed",
                deal_id=deal_id,
                reason="broker_closed",
                **({"trade_retention": retention} if retention else {}),
            )
            self._record_exit(epic)
        if not closed:
            return
        for leg in tp1_closed:
            entry_cycle_id = self._entry_cycle_id(leg)
            if entry_cycle_id is not None:
                # The broker closed leg 1 at its own take profit, so the bar-driven
                # TP1 branch never sees it. Protect only siblings from this entry
                # cycle; never move a different cycle's stops.
                self._protect_after_leg_one(epic, positions, cycle_id, entry_cycle_id)
        self._last_exit_at = at
        note_exit = getattr(self._signal, "note_exit", None)
        if callable(note_exit):
            note_exit(at)
        # Do not emit a second, P&L-less ``CLOSED`` notification here.  The
        # ClosedTradeSync poller is the authoritative source for broker history and
        # sends one grouped result with the realized amount and closing reason.  The
        # prior message raced that poller and made one close look like several trades.
        total_size = sum((state.original_size for state in closed), Decimal("0"))
        self._journal_event(
            cycle_id,
            "close_detected_pending_result",
            epic=epic,
            closed_legs=len(closed),
            closed_size=str(total_size),
        )
        self._persist_state()

    def _protect_after_leg_one(
        self,
        epic: str,
        positions: tuple[Position, ...],
        cycle_id: str,
        entry_cycle_id: str,
    ) -> None:
        """Mark TP1 as reached for the open sibling legs and try the break-even move."""
        for position in positions:
            sibling = self._managed.get(position.deal_id)
            if (
                sibling is None
                or sibling.shadow
                or sibling.epic != epic
                or sibling.leg_target not in (2, 3)
                or self._entry_cycle_id(sibling) != entry_cycle_id
            ):
                continue
            sibling.hit.add(1)
            if not sibling.entry_stop_moved:
                self._move_stop_to_entry(position, sibling, cycle_id)

    @staticmethod
    def _entry_cycle_id(state: _ManagedPosition) -> str | None:
        trade = state.retention.get("trade")
        if not isinstance(trade, Mapping):
            return None
        cycle_id = trade.get("cycle_id")
        return cycle_id if isinstance(cycle_id, str) and cycle_id else None

    def _close_activity_for_reconcile(
        self, positions: tuple[Position, ...], now: datetime
    ) -> tuple[Mapping[str, object], ...]:
        """Fetch close evidence once per poll, with a short retry throttle."""
        if self._activity_provider is None:
            self._close_activity_fresh = True
            return ()
        if (
            self._close_activity_queried_at is not None
            and now - self._close_activity_queried_at < _BROKER_CLOSE_RETRY_INTERVAL
        ):
            self._close_activity_fresh = False
            return self._close_activity_rows
        pending = [
            state
            for deal_id, state in self._managed.items()
            if (
                not state.shadow
                and state.leg_target == 1
                and all(position.deal_id != deal_id for position in positions)
            )
        ]
        if not pending:
            self._close_activity_fresh = False
            return self._close_activity_rows
        earliest = min(
            (state.broker_closed_at for state in pending if state.broker_closed_at is not None),
            default=now - timedelta(minutes=15),
        )
        start = earliest - _BROKER_CLOSE_LOOKBACK
        end = now + timedelta(minutes=1)
        self._close_activity_queried_at = now
        self._close_activity_fresh = True
        try:
            self._close_activity_rows = tuple(self._activity_provider(start, end))
        except Exception:  # noqa: BLE001 - activity is evidence, never a trading dependency
            self._close_activity_rows = ()
            LOGGER.warning("tai broker close activity unavailable")
        return self._close_activity_rows

    def _broker_close_was_take_profit(
        self, deal_id: str, rows: Sequence[Mapping[str, object]]
    ) -> bool | None:
        if self._activity_provider is None:
            return None
        saw_stop_or_close = False
        for row in rows:
            if not isinstance(row, Mapping) or not self._activity_mentions_deal(row, deal_id):
                continue
            source = str(row.get("source") or "").strip().upper()
            if source == "TP":
                return True
            if source in {"SL", "USER", "CLOSE_OUT", "DEALER", "SYSTEM"}:
                if source in {"SL", "CLOSE_OUT"}:
                    saw_stop_or_close = True
        return False if saw_stop_or_close else None

    @staticmethod
    def _activity_mentions_deal(row: Mapping[str, object], deal_id: str) -> bool:
        for key, value in row.items():
            key_text = str(key).lower().replace("_", "")
            if key_text in {"dealid", "positionid", "dealreference"} and str(value) == deal_id:
                return True
            if isinstance(value, Mapping) and TaiDemoRunner._activity_mentions_deal(value, deal_id):
                return True
            if isinstance(value, Sequence) and not isinstance(value, str | bytes):
                if any(
                    isinstance(item, Mapping)
                    and TaiDemoRunner._activity_mentions_deal(item, deal_id)
                    for item in value
                ):
                    return True
        return False

    def _manage_exits(self, bar: ClosedBar, cycle_id: str) -> None:
        if self._dry_run:
            self._manage_shadow_exits(bar, cycle_id)
            return
        positions = tuple(self._positions.get_positions())
        self._reconcile_closed(bar.epic, positions, cycle_id, bar.at)
        for position in positions:
            if position.epic != bar.epic:
                continue
            state = self._managed.get(position.deal_id)
            if state is None:
                continue
            current_size = position.size
            if state.leg_target is not None:
                target_index = state.leg_target
                target = state.targets[target_index - 1]
                if target_index != 1 and 1 in state.hit and not state.entry_stop_moved:
                    # TP1 is done but the break-even move was deferred or failed: retry.
                    self._move_stop_to_entry(position, state, cycle_id)
                if target_index not in state.hit and self._target_hit(state.direction, bar, target):
                    state.hit.add(target_index)
                    if target_index == 1:
                        # TP1 protects the two remaining legs before this leg is closed.
                        for remaining in positions:
                            if remaining.deal_id == position.deal_id:
                                continue
                            remaining_state = self._managed.get(remaining.deal_id)
                            if remaining_state is not None and not remaining_state.entry_stop_moved:
                                self._move_stop_to_entry(remaining, remaining_state, cycle_id)
                    self._broker_position_snapshot(
                        cycle_id,
                        position.deal_id,
                        "close_request",
                        position=position,
                        close_reason=f"target_{target_index}",
                        closed_size=current_size,
                    )
                    try:
                        self._note_broker_activity()
                        self._positions.close_position(position.deal_id)
                    except Exception as exc:  # noqa: BLE001 - broker target still protects it
                        self._exit_failed(position.deal_id, "leg_close_failed", exc, cycle_id)
                        continue
                    finally:
                        self._note_broker_activity()
                    self._broker_position_snapshot(
                        cycle_id,
                        position.deal_id,
                        "close_confirmed",
                        close_reason=f"target_{target_index}",
                        closed_size=current_size,
                    )
                    retention = dict(state.retention)
                    self._managed.pop(position.deal_id, None)
                    self._last_exit_at = bar.at
                    self._journal_event(
                        cycle_id,
                        "exit",
                        deal_id=position.deal_id,
                        reason=f"target_{target_index}",
                        leg=target_index,
                        trade_retention=retention,
                    )
                    self._record_exit(bar.epic)
                    self._send_alert(
                        f"PARTIAL EXIT {bar.epic}: TP{target_index} reached\n"
                        f"Time: {self._riyadh_time()}\n\n"
                        f"Target: {self._num(target)}\n"
                        f"Closed: {self._num(current_size)}\n"
                        "Three-leg position remains protected."
                    )
                    self._persist_state()
                continue
            if 1 in state.hit and not state.entry_stop_moved:
                # An earlier attempt failed (price too close, broker busy): retry each bar.
                self._move_stop_to_entry(position, state, cycle_id)
            for index, target in enumerate(state.targets, start=1):
                if index in state.hit or not self._target_hit(state.direction, bar, target):
                    continue
                if index == 1 and not state.entry_stop_moved:
                    self._move_stop_to_entry(position, state, cycle_id)
                if index == 3:
                    self._broker_position_snapshot(
                        cycle_id,
                        position.deal_id,
                        "close_request",
                        position=position,
                        close_reason="target_3",
                        closed_size=current_size,
                    )
                    try:
                        self._note_broker_activity()
                        self._positions.close_position(position.deal_id)
                    except Exception as exc:  # noqa: BLE001 - the broker target still closes it
                        self._exit_failed(position.deal_id, "close_failed", exc, cycle_id)
                        break
                    finally:
                        self._note_broker_activity()
                    self._broker_position_snapshot(
                        cycle_id,
                        position.deal_id,
                        "close_confirmed",
                        close_reason="target_3",
                        closed_size=current_size,
                    )
                    retention = dict(state.retention)
                    self._managed.pop(position.deal_id, None)
                    self._last_exit_at = bar.at
                    note_exit = getattr(self._signal, "note_exit", None)
                    if callable(note_exit):
                        note_exit(bar.at)
                    self._journal_event(
                        cycle_id,
                        "exit",
                        deal_id=position.deal_id,
                        reason="target_3",
                        trade_retention=retention,
                    )
                    self._record_exit(bar.epic)
                    self._send_alert(
                        f"EXIT {bar.epic}: TP3 reached\n"
                        f"Time: {self._riyadh_time()}\n"
                        "\n"
                        f"Target: {self._num(target)}\n"
                        f"Closed: {self._num(current_size)} (the remainder)\n"
                        "Trade finished."
                    )
                    self._persist_state()
                    break
                if not self.settings.three_legs:
                    # A single broker position cannot be safely scaled by sending an
                    # opposite order on Capital.com.  In one-leg mode, keep the full
                    # position, protect it at TP1, and wait for TP3 to close it.  This
                    # is deliberately explicit in Telegram instead of pretending a
                    # partial close happened.
                    state.hit.add(index)
                    self._journal_event(
                        cycle_id,
                        "single_leg_target_reached",
                        deal_id=position.deal_id,
                        target=index,
                        size=current_size,
                    )
                    self._send_alert(
                        f"TP{index} REACHED {bar.epic} (single-leg mode)\n"
                        f"Time: {self._riyadh_time()}\n\n"
                        f"Target: {self._num(target)}\n"
                        f"Position held: {self._num(current_size)}\n"
                        + (
                            "Stop-to-entry is being retried until broker accepts it."
                            if index == 1 and not state.entry_stop_moved
                            else "No partial close was attempted; TP3 remains the exit."
                        )
                    )
                    self._persist_state()
                    continue
                close_partial = getattr(self._positions, "close_partial", None)
                if callable(close_partial):
                    amount = self._partial_amount(state, current_size, index)
                    if amount > 0 and amount < current_size:
                        retry = index in state.blocked_exits
                        try:
                            self._note_broker_activity()
                            close_partial(position.deal_id, amount)
                        except Exception as exc:  # noqa: BLE001 - stop and target still protect it
                            state.blocked_exits.add(index)
                            self._exit_failed(
                                position.deal_id,
                                "scale_out_failed",
                                exc,
                                cycle_id,
                                context=(
                                    f"TP{index} was reached but the position did not move. "
                                    "The protective stop remains active; retrying on the next "
                                    "closed bar."
                                ),
                            )
                            self._persist_state()
                            continue
                        finally:
                            self._note_broker_activity()
                        state.blocked_exits.discard(index)
                        state.hit.add(index)
                        current_size -= amount
                        self._journal_event(
                            cycle_id,
                            "scale_out",
                            deal_id=position.deal_id,
                            target=index,
                            amount=amount,
                            fraction=str(self._exit_fraction(index)),
                        )
                        result_state = "retry succeeded" if retry else "completed"
                        self._send_alert(
                            f"PARTIAL EXIT {bar.epic}: TP{index} reached ({result_state})\n"
                            f"Time: {self._riyadh_time()}\n"
                            "\n"
                            f"Target: {self._num(target)}\n"
                            f"Closed: {self._num(amount)}\n"
                            f"Remaining: {self._num(current_size)}"
                        )
                    else:
                        self._journal_event(
                            cycle_id,
                            "scale_out_unavailable",
                            deal_id=position.deal_id,
                            target=index,
                        )
                self._persist_state()

    @staticmethod
    def _fallback_tick_size(position: Position) -> Decimal:
        """Return a conservative price-unit buffer when persisted rules lack a tick."""
        # Current broker prices are normally serialized with their tick precision.  Use
        # the coarsest fractional precision present; retain 0.1 as a safe fallback
        # for old integer-formatted state.  This is only a strict-side buffer: the
        # broker rules provider remains authoritative whenever it supplies tick_size.
        raw = [
            value.as_tuple().exponent
            for value in (position.level, position.stop_level)
            if isinstance(value, Decimal) and value.is_finite() and value > 0
        ]
        exponents = [exponent for exponent in raw if isinstance(exponent, int)]
        fractional = max((exponent for exponent in exponents if exponent < 0), default=-1)
        return Decimal(1).scaleb(fractional)

    @staticmethod
    def _is_position_level_rejection(exc: Exception) -> bool:
        reason = str(exc).lower()
        return (
            "buy stop must remain below the position level" in reason
            or "sell stop must remain above the position level" in reason
        )

    @staticmethod
    def _market_distance_stop(
        direction: Direction,
        reference: Decimal,
        minimum: Decimal,
        tick: Decimal,
    ) -> Decimal | None:
        """Return a tick-aligned stop one tick beyond the broker minimum."""
        if not all(value.is_finite() and value > 0 for value in (reference, minimum, tick)):
            return None
        if direction is Direction.BUY:
            raw = reference - minimum - tick
            return (raw / tick).to_integral_value(rounding=ROUND_FLOOR) * tick
        raw = reference + minimum + tick
        return (raw / tick).to_integral_value(rounding=ROUND_CEILING) * tick

    def _move_stop_to_entry(
        self, position: Position, state: _ManagedPosition, cycle_id: str
    ) -> None:
        """Move the protective stop to broker-safe break-even when the quote allows it.

        Capital.com validates a stop against the live bid/ask and its minimum
        distance, not only against the position level.  If price has already
        retraced through the requested break-even level, retain the original
        protective stop and defer the update until a later bar is valid.
        """
        retry_attempt = state.entry_stop_attempts + 1
        is_retry = state.entry_stop_attempts > 0
        state.entry_stop_attempts = retry_attempt
        stop = state.entry
        if is_retry:
            # Keep the retry as a structured, per-leg lifecycle event.  The
            # human alert is intentionally throttled, but this record proves
            # that a deferred break-even request was revisited on a later bar
            # for the exact leg rather than silently being dropped.
            self._journal_event(
                cycle_id,
                "stop_to_entry_retry",
                deal_id=position.deal_id,
                leg_target=state.leg_target,
                retry_attempt=retry_attempt,
                requested_stop=str(stop),
                trigger="next_closed_bar",
            )
        # Capital.com requires a BUY stop to be strictly below the position
        # level (and a SELL stop strictly above it).  An exact entry stop was
        # therefore rejected after TP1.  When instrument rules are available,
        # leave one tick of broker-valid buffer while keeping the stop as close
        # to break-even as the fill permits.  Generic test/paper gateways keep
        # the historical exact-entry behavior when no tick is available.
        tick = state.tick_size
        min_stop_distance = None
        bid = None
        ask = None
        if self._rules_provider is not None:
            try:
                rules = self._rules_provider(position.epic)
                candidate = getattr(rules, "tick_size", None)
                if (
                    tick is None
                    and isinstance(candidate, Decimal)
                    and candidate.is_finite()
                    and candidate > 0
                ):
                    tick = candidate
                candidate = getattr(rules, "min_stop_distance", None)
                if isinstance(candidate, Decimal) and candidate.is_finite() and candidate > 0:
                    min_stop_distance = candidate
                candidate = getattr(rules, "bid", None)
                if isinstance(candidate, Decimal) and candidate.is_finite() and candidate > 0:
                    bid = candidate
                candidate = getattr(rules, "ask", None)
                if isinstance(candidate, Decimal) and candidate.is_finite() and candidate > 0:
                    ask = candidate
            except Exception:  # noqa: BLE001 - preserve the original stop on lookup failure
                min_stop_distance = None
                bid = None
                ask = None
        if tick is None or tick <= 0:
            tick = self._fallback_tick_size(position)
        if state.direction is Direction.BUY and stop >= position.level:
            stop = position.level - tick
        elif state.direction is Direction.SELL and stop <= position.level:
            stop = position.level + tick
        if position.stop_level is not None and (
            (state.direction is Direction.BUY and stop < position.stop_level)
            or (state.direction is Direction.SELL and stop > position.stop_level)
        ):
            first_defer = not state.entry_stop_blocked
            state.entry_stop_blocked = True
            self._journal_event(
                cycle_id,
                "stop_to_entry_deferred",
                deal_id=position.deal_id,
                reason="protective_stop",
                requested_stop=str(stop),
                existing_stop=str(position.stop_level),
            )
            if first_defer:
                self._send_alert(
                    f"STOP NOT MOVED TO ENTRY {position.epic}\n"
                    f"Time: {self._riyadh_time()}\n\n"
                    "Reason: the broker's current protective stop is already "
                    "tighter than the requested break-even level.\n"
                    "Status: existing protective stop remains active; retrying on "
                    "the next closed bar."
                )
            self._persist_state()
            return
        partial_stop = False
        if min_stop_distance is not None:
            reference = bid if state.direction is Direction.BUY else ask
            invalid = reference is None
            if reference is not None:
                invalid = stop > reference if state.direction is Direction.BUY else stop < reference
                if not invalid:
                    invalid = abs(reference - stop) < min_stop_distance
            if invalid:
                candidate = None
                if reference is not None:
                    candidate = self._market_distance_stop(
                        state.direction, reference, min_stop_distance, tick
                    )
                tighter = False
                candidate_valid = False
                if (
                    candidate is not None
                    and reference is not None
                    and position.stop_level is not None
                ):
                    tighter = (
                        state.direction is Direction.BUY and candidate > position.stop_level
                    ) or (state.direction is Direction.SELL and candidate < position.stop_level)
                    candidate_valid = (
                        state.direction is Direction.BUY and candidate < reference
                    ) or (state.direction is Direction.SELL and candidate > reference)
                if candidate_valid and tighter:
                    assert candidate is not None
                    stop = candidate
                    partial_stop = True
                    state.entry_stop_blocked = True
                else:
                    first_defer = not state.entry_stop_blocked
                    state.entry_stop_blocked = True
                    self._journal_event(
                        cycle_id,
                        "stop_to_entry_deferred",
                        deal_id=position.deal_id,
                        reason="market_distance",
                        requested_stop=str(stop),
                        reference_price=str(reference) if reference is not None else None,
                        minimum_stop_distance=str(min_stop_distance),
                    )
                    self._spread_alerted.add((position.deal_id, "stop_to_entry_deferred"))
                    if first_defer:
                        self._send_alert(
                            f"STOP NOT MOVED TO ENTRY {position.epic}\n"
                            f"Time: {self._riyadh_time()}\n\n"
                            f"Requested stop: {self._num(stop)}\n"
                            "Reason: no broker-safe tighter stop is available from the current "
                            "quote.\nStatus: original protective stop remains active; retrying "
                            "on the next closed bar."
                        )
                    self._persist_state()
                    return
            else:
                state.entry_stop_blocked = False
        try:
            self._note_broker_activity()
            self._positions.modify_position(
                position.deal_id,
                stop_level=stop,
                profit_level=(
                    state.targets[state.leg_target - 1]
                    if state.leg_target is not None
                    else state.targets[2]
                ),
            )
        except Exception as exc:  # noqa: BLE001 - the original stop still protects it
            # This message is generated by our own Capital.com adapter guard,
            # usually because a position snapshot changed between the read above and
            # the modify call.  Treat it as a defer, not as a broker refusal or a
            # failed execution; keep the original protective stop and retry once the
            # next bar supplies a fresh position snapshot.
            if self._is_position_level_rejection(exc):
                first_defer = not state.entry_stop_blocked
                state.entry_stop_blocked = True
                self._journal_event(
                    cycle_id,
                    "stop_to_entry_deferred",
                    deal_id=position.deal_id,
                    reason="position_level",
                    requested_stop=str(stop),
                    current_position_level=str(position.level),
                )
                if first_defer:
                    self._send_alert(
                        f"STOP NOT MOVED TO ENTRY {position.epic}\n"
                        f"Time: {self._riyadh_time()}\n\n"
                        "Reason: the position changed before the stop update; "
                        "the bot kept the existing protective stop.\n"
                        "Status: retrying on the next closed bar."
                    )
                self._persist_state()
                return
            # A 400 can race with a broker-side stop/close between the position
            # snapshot and the PUT.  Reconcile once so a closed position is not
            # retried forever; if it is still open, defer the update and retain
            # the original stop rather than spamming an invalid request.
            if getattr(exc, "status_code", None) == 400:
                try:
                    live_ids = {item.deal_id for item in self._positions.get_positions()}
                except Exception:  # noqa: BLE001 - preserve the original failure path
                    live_ids = None
                if live_ids is not None:
                    if position.deal_id not in live_ids:
                        self._managed.pop(position.deal_id, None)
                        self._journal_event(
                            cycle_id,
                            "reconcile_closed",
                            deal_id=position.deal_id,
                            reason="broker_closed_during_stop_update",
                        )
                        self._persist_state()
                        return
                    state.entry_stop_blocked = True
                    self._journal_event(
                        cycle_id,
                        "stop_to_entry_deferred",
                        deal_id=position.deal_id,
                        reason=getattr(exc, "error_code", None) or "broker_rejected",
                        requested_stop=str(stop),
                    )
                    self._persist_state()
            self._exit_failed(
                position.deal_id,
                "stop_to_entry_failed",
                exc,
                cycle_id,
                context=(
                    "break-even was not applied; the original protective stop remains active "
                    "and the bot will retry on the next closed bar"
                ),
            )
            return
        finally:
            self._note_broker_activity()
        self._broker_position_snapshot(
            cycle_id,
            position.deal_id,
            "stop_move",
            requested_stop=stop,
        )
        if partial_stop:
            self._journal_event(
                cycle_id,
                "stop_to_entry_partial",
                deal_id=position.deal_id,
                level=str(stop),
                requested_stop=str(state.entry),
                reason="market_distance",
            )
            key = (position.deal_id, "stop_to_entry_partial")
            if key not in self._spread_alerted:
                self._spread_alerted.add(key)
                self._send_alert(
                    f"STOP MOVED CLOSER TO ENTRY {position.epic}\n"
                    f"Time: {self._riyadh_time()}\n\n"
                    f"New stop: {self._num(stop)}\n"
                    "Broker minimum distance still prevents entry; retrying on the next "
                    "closed bar."
                )
            self._persist_state()
            return
        state.entry_stop_moved = True
        state.entry_stop_blocked = False
        self._journal_event(cycle_id, "stop_to_entry", deal_id=position.deal_id)
        self._send_alert(
            f"STOP MOVED TO ENTRY {position.epic}\n"
            f"Time: {self._riyadh_time()}\n"
            "\n"
            f"New stop: {self._num(stop)}\n"
            "The trade is protected at broker-safe break-even; TP3 stays as the target."
        )

    def _exit_failed(
        self,
        deal_id: str,
        event: str,
        exc: Exception,
        cycle_id: str,
        *,
        context: str | None = None,
    ) -> None:
        LOGGER.warning("tai demo %s deal=%s reason=%s", event, deal_id, type(exc).__name__)
        self._journal_event(cycle_id, event, deal_id=deal_id, reason=str(exc)[:200])
        key = (deal_id, event)
        if key not in self._spread_alerted:
            self._spread_alerted.add(key)
            message = f"{event} for {deal_id}: {str(exc)[:120]}"
            if context:
                message += f"\nStatus: {context}"
            self._send_alert(message)

    def _manage_shadow_exits(self, bar: ClosedBar, cycle_id: str) -> None:
        for deal_id, state in tuple(self._managed.items()):
            if not state.shadow or state.epic != bar.epic:
                continue
            current_size = state.remaining_size or state.original_size
            target_indices = (
                (state.leg_target,)
                if state.leg_target is not None
                else range(1, len(state.targets) + 1)
            )
            for index in target_indices:
                target = state.targets[index - 1]
                if index in state.hit or not self._target_hit(state.direction, bar, target):
                    continue
                state.hit.add(index)
                if index == 1 and not state.entry_stop_moved:
                    state.entry_stop_moved = True
                    for sibling_id, sibling in self._managed.items():
                        if (
                            sibling_id != deal_id
                            and sibling.shadow
                            and sibling.epic == state.epic
                            and sibling.leg_target is not None
                        ):
                            sibling.entry_stop_moved = True
                    self._journal_event(cycle_id, "stop_to_entry", deal_id=deal_id)
                    self._send_alert(f"stop moved to entry for {bar.epic}")
                if index == 3 or state.leg_target is not None:
                    self._managed.pop(deal_id, None)
                    self._last_exit_at = bar.at
                    note_exit = getattr(self._signal, "note_exit", None)
                    if callable(note_exit):
                        note_exit(bar.at)
                    self._journal_event(cycle_id, "exit", deal_id=deal_id, reason="target_3")
                    self._record_exit(bar.epic)
                    self._send_alert(f"exit {bar.epic} target_3")
                    self._persist_state()
                    break
                amount = self._partial_amount(state, current_size, index)
                if amount > 0 and amount < current_size:
                    current_size -= amount
                    state.remaining_size = current_size
                    self._journal_event(
                        cycle_id,
                        "scale_out",
                        deal_id=deal_id,
                        target=index,
                        amount=amount,
                        fraction=str(self._exit_fraction(index)),
                    )
                    self._send_alert(f"partial exit {bar.epic} target_{index}")
                else:
                    self._journal_event(
                        cycle_id, "scale_out_unavailable", deal_id=deal_id, target=index
                    )
                self._persist_state()

            if deal_id not in self._managed:
                continue
            stop_level = (
                state.entry
                if state.entry_stop_moved
                else (
                    state.entry - state.risk
                    if state.direction is Direction.BUY
                    else state.entry + state.risk
                )
            )
            if not self._stop_hit(state.direction, bar, stop_level):
                continue
            reason = "stop_entry" if state.entry_stop_moved else "stop"
            self._managed.pop(deal_id, None)
            self._last_exit_at = bar.at
            note_exit = getattr(self._signal, "note_exit", None)
            if callable(note_exit):
                note_exit(bar.at)
            self._journal_event(cycle_id, "exit", deal_id=deal_id, reason=reason)
            self._record_exit(bar.epic)
            self._send_alert(f"flat {bar.epic} {reason}")
            self._persist_state()

    def _flatten(self, cycle_id: str) -> None:
        if self._dry_run:
            for deal_id, state in tuple(self._managed.items()):
                if state.shadow:
                    self._managed.pop(deal_id, None)
            self._persist_state()
            self._journal_event(cycle_id, "kill_switch", reason="flatten_requested")
            self._send_alert("kill switch flattened positions")
            return
        for position in tuple(self._positions.get_positions()):
            tracked = self._managed.get(position.deal_id)
            retention = dict(tracked.retention) if tracked is not None else None
            try:
                self._note_broker_activity()
                self._positions.close_position(position.deal_id)
            finally:
                if retention:
                    self._journal_event(
                        cycle_id,
                        "kill_switch_close",
                        deal_id=position.deal_id,
                        trade_retention=retention,
                    )
                self._managed.pop(position.deal_id, None)
                self._note_broker_activity()
        self._persist_state()
        self._journal_event(cycle_id, "kill_switch", reason="flatten_requested")
        self._send_alert("kill switch flattened positions")

    @staticmethod
    def _target_hit(direction: Direction, bar: ClosedBar, target: Decimal) -> bool:
        return bar.high >= target if direction is Direction.BUY else bar.low <= target

    @staticmethod
    def _stop_hit(direction: Direction, bar: ClosedBar, stop: Decimal) -> bool:
        return bar.low <= stop if direction is Direction.BUY else bar.high >= stop

    def _requested_size(self, rules: TaiInstrumentRules | None) -> Decimal | None:
        if rules is None:
            return None
        if self._balance_provider is None:
            if self._rules_provider is not None and self.settings.start_balance > 0:
                # Legacy injected gateways may provide instrument rules without a
                # balance reader. Keep those deterministic fixtures on the explicit
                # configured base lot; production wiring always supplies a provider.
                aligned = (self.settings.base_lot / rules.size_step).to_integral_value(
                    rounding=ROUND_DOWN
                ) * rules.size_step
                if aligned < rules.min_size:
                    raise TaiDemoRefused("requested demo size is below the broker minimum size")
                return aligned
            raise TaiDemoRefused("demo balance provider is required")
        balance = self._balance_provider()
        if not isinstance(balance, Decimal) or not balance.is_finite() or balance <= 0:
            raise TaiDemoRefused("demo balance must be a positive finite Decimal")
        # A saved baseline belongs to this account/workspace and must win over the
        # process default.  Without this lookup, an existing account with a saved
        # $20k baseline silently fell back to the new-account $1k default and its
        # lots grew roughly 20x after every restart.
        try:
            start = self._start_balances.get() if self._start_balances is not None else None
        except StartBalanceUnreadable as exc:
            raise TaiDemoRefused(f"start balance unavailable: {exc}") from exc
        if start is None:
            start = self.settings.start_balance
        if start <= 0:
            start = self._automatic_start_balance(balance)
        raw = max(self.settings.base_lot, self.settings.base_lot * balance / start)
        aligned = (raw / rules.size_step).to_integral_value(rounding=ROUND_DOWN) * rules.size_step
        if aligned < rules.min_size:
            raise TaiDemoRefused("requested demo size is below the broker minimum size")
        return aligned

    def _automatic_start_balance(self, balance: Decimal) -> Decimal:
        """The account's saved start balance; the first sizing saves the balance it sees."""
        if self._start_balances is None:
            raise TaiDemoRefused(
                "no start balance: set TAI_DEMO_START_BALANCE or let the bot record it "
                "from the account"
            )
        try:
            start, recorded = self._start_balances.record_if_missing(balance)
        except StartBalanceUnreadable as exc:
            raise TaiDemoRefused(f"start balance unavailable: {exc}") from exc
        if recorded:
            self._journal_event("", "start_balance_recorded", start_balance=str(start))
            self._send_alert(
                f"Start balance recorded from the account: {start}. Lots start at "
                f"{self.settings.base_lot} and grow with the balance."
            )
        return start

    def _build_order(
        self, signal: TaiSignal, cycle_id: str, requested_size: Decimal | None
    ) -> OrderRequest:
        """Support both the original two-argument factory and size-aware factories."""
        try:
            parameters = inspect.signature(self._order_factory).parameters.values()
            positional = [
                parameter
                for parameter in parameters
                if parameter.kind
                in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
        except (TypeError, ValueError):
            positional = []
        if requested_size is not None and len(positional) >= 3:
            return self._order_factory(signal, cycle_id, requested_size)
        return self._order_factory(signal, cycle_id)

    @staticmethod
    def _exit_fraction(index: int) -> Decimal:
        return (Decimal("0.4"), Decimal("0.3"), Decimal("0.3"))[index - 1]

    @classmethod
    def _partial_amount(cls, state: _ManagedPosition, current_size: Decimal, index: int) -> Decimal:
        fraction = cls._exit_fraction(index)
        if state.size_step is None:
            # Legacy injected mock gateways have no broker metadata; retain their
            # deterministic third-size behavior while production uses broker steps.
            return min(current_size, state.original_size / Decimal("3"))
        raw = state.original_size * fraction
        rounded = (raw / state.size_step).to_integral_value(
            rounding=ROUND_HALF_UP
        ) * state.size_step
        capped = (current_size / state.size_step).to_integral_value(
            rounding=ROUND_DOWN
        ) * state.size_step
        return min(rounded, capped)

    def _journal_event(self, cycle_id: str, event: str, **details: object) -> None:
        # Attach the same trade context to stop/scale/exit/reconciliation events
        # so a deal can be joined back to its alert and plan after a restart.
        deal_id = details.get("deal_id")
        if deal_id is not None and "trade_retention" not in details:
            state = self._managed.get(str(deal_id))
            if state is not None and state.retention:
                details["trade_retention"] = state.retention
        payload: dict[str, object] = {
            "cycle_id": cycle_id,
            "event": event,
            "label": EXPERIMENT_LABEL,
            **details,
        }
        self._journal(payload)

    def _retention_context(
        self,
        signal: TaiSignal,
        cycle_id: str,
        *,
        fill: object | None = None,
        size: object | None = None,
        leg: int | None = None,
        htf_snapshot: Mapping[str, object] | None = None,
        market_context: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Return JSON-safe, read-only context for the per-trade loss autopsy."""
        snapshot: Mapping[str, object] = {}
        provider_snapshot = getattr(self._signal, "retention_snapshot", None)
        if callable(provider_snapshot):
            try:
                candidate = provider_snapshot()
                if isinstance(candidate, Mapping):
                    snapshot = dict(candidate)
            except Exception:  # noqa: BLE001 - retention must never block trading
                LOGGER.warning("tai retention snapshot unavailable", exc_info=True)
        plan = {
            "direction": signal.direction.value,
            "entry": str(signal.entry),
            "stop": str(signal.stop),
            "targets": [str(target) for target in signal.levels()],
            "note": signal.note,
        }
        trade: dict[str, object] = {"cycle_id": cycle_id, "plan": plan}
        if fill is not None:
            trade["fill_price"] = str(fill)
        if size is not None:
            trade["size"] = str(size)
        if leg is not None:
            trade["leg"] = leg
        return {
            "trade": trade,
            "signal_bar": snapshot.get("signal_bar"),
            "indicators": snapshot.get("indicators", {}),
            "candle_path": [],
            "htf_snapshot": (dict(htf_snapshot) if isinstance(htf_snapshot, Mapping) else None),
            "market_context": (
                dict(market_context)
                if isinstance(market_context, Mapping)
                else build_market_context(htf_snapshot=htf_snapshot)
            ),
        }

    @staticmethod
    def _num(value: object) -> str:
        try:
            return format(Decimal(str(value)).normalize(), "f")
        except Exception:  # noqa: BLE001 - display only
            return str(value)

    def _entry_text(
        self,
        epic: str,
        signal: TaiSignal,
        size: object,
        fill: object,
        one_r_value: Decimal | None,
        *,
        prefix: str = "ENTRY",
        cycle_id: str | None = None,
        deal_ids: Sequence[str] | None = None,
    ) -> str:
        n = self._num
        tp1, tp2, tp3 = signal.levels()
        risk = abs(signal.entry - signal.stop)
        risk_usd = f" (1R = ${n(one_r_value.quantize(Decimal('0.01')))})" if one_r_value else ""
        if "TradingView explicit plan" in signal.note:
            plan_source = "Plan source: TradingView supplied entry/SL/TP levels"
        elif "TradingView" in signal.note:
            plan_source = (
                "Plan source: bot reconstruction from TradingView close + live broker quote"
            )
        else:
            plan_source = "Plan source: bot strategy"
        identifiers = []
        if cycle_id:
            identifiers.append(f"Cycle: {cycle_id}")
        if deal_ids:
            label = "Deal" if len(deal_ids) == 1 else "Deals"
            identifiers.append(f"{label}: {', '.join(str(deal) for deal in deal_ids)}")
        text = (
            f"{prefix} {signal.direction.value} {epic}\n"
            f"Time: {self._riyadh_time()}\n"
            "\n"
            f"{plan_source}\n"
        )
        if identifiers:
            text += "\n".join(identifiers) + "\n"
        return text + (
            f"Size: {n(size)}\n"
            f"Entry: {n(fill)}\n"
            "\n"
            f"SL: {n(signal.stop)}\n"
            f"Risk: {n(risk)} pts{risk_usd}\n"
            "\n"
            f"TP1: {n(tp1)}\n"
            f"TP2: {n(tp2)}\n"
            f"TP3: {n(tp3)}\n"
            "\n"
            "Plan: 40% at TP1 (stop moves to entry), 30% at TP2, 30% at TP3"
            + (f"\nNote: {signal.note}" if signal.note else "")
        )

    @staticmethod
    def _riyadh_time() -> str:
        return datetime.now(RIYADH).strftime("%d %b %H:%M") + " (Riyadh)"

    def _send_alert(self, message: str) -> None:
        prefix = "DRY-RUN: " if self._dry_run else ""
        self._alert(f"{prefix}Account: {self.settings.account_label}\nTai: {message}")

    def _report_blocked_signal(
        self, cycle_id: str, epic: str, source: str, direction: Direction, *, killed: bool
    ) -> None:
        """Record an alert stopped by a pause or kill and remind the owner.

        Reporting only: it never changes the control state and never raises.
        """
        reason = "kill_switch_active" if killed else "execution_paused"
        try:
            self._journal_event(
                cycle_id,
                "external_signal_blocked",
                epic=epic,
                source=source,
                direction=direction.value,
                reason=reason,
            )
        except Exception:  # noqa: BLE001 - a record failure must not change the outcome
            LOGGER.warning("blocked signal could not be recorded", exc_info=True)
        key = (epic, reason)
        now = time.monotonic()
        previous = self._blocked_alerted_at.get(key)
        if previous is not None and now - previous < BLOCKED_SIGNAL_REMINDER_SECONDS:
            return
        try:
            self._send_alert(
                blocked_signal_text(
                    epic, direction.value, killed=killed, time_text=self._riyadh_time()
                )
            )
        except Exception:  # noqa: BLE001 - a message failure must not change the outcome
            LOGGER.warning("blocked signal reminder could not be sent", exc_info=True)
            return
        self._blocked_alerted_at[key] = now

    @staticmethod
    def _spread_refusal(
        signal: TaiSignal, rules: TaiInstrumentRules | None
    ) -> tuple[str, dict[str, Decimal]] | None:
        """Return a fail-closed spread refusal, preserving legacy no-rules tests."""
        if rules is None:
            return None
        if rules.tick_size is None or rules.bid is None or rules.ask is None:
            return ("spread_quote_unavailable", {})
        spread = rules.ask - rules.bid
        stop_distance = abs(signal.entry - signal.stop)
        limit = max(SPREAD_RISK_FRACTION * stop_distance, MIN_SPREAD_TICKS * rules.tick_size)
        if spread <= limit:
            return None
        return (
            "spread_too_wide",
            {
                "bid": rules.bid,
                "ask": rules.ask,
                "spread": spread,
                "spread_limit": limit,
                "stop_distance": stop_distance,
                "tick_size": rules.tick_size,
            },
        )

    @staticmethod
    def _context_section_has_data(context: Mapping[str, object], name: str) -> bool:
        section = context.get(name)
        if not isinstance(section, Mapping):
            return False
        return any(
            value is not None
            for key, value in section.items()
            if key not in {"value", "missing_reason"}
        )

    def _last_bar_volume_context(self, epic: str, captured_at: datetime) -> dict[str, object]:
        bar = self._last_bar
        if bar is None or bar.epic != epic:
            return {
                "volume": None,
                "bar_closed": None,
                "is_partial": None,
                "provider": "recorder",
                "source": "recorder_last_closed_bar",
                "captured_at": captured_at.isoformat(),
                "missing_reason": "recorder_bar_not_available",
            }
        value = bar.volume
        return {
            "volume": str(value),
            "relative_volume": None,
            "lookback_period": None,
            "baseline_kind": None,
            "sample_count": 1,
            "bar_open_time": bar.at.isoformat(),
            "bar_closed": bar.closed,
            "is_partial": not bar.closed,
            "provider": "recorder",
            "source": "recorder_last_closed_bar",
            "captured_at": captured_at.isoformat(),
            "missing_reason": "volume_not_exposed" if value == 0 else None,
        }

    @staticmethod
    def _blank_outcomes() -> _EpicOutcomes:
        return _EpicOutcomes()

    def health_snapshot(self) -> dict[str, dict[str, object]]:
        """Return secret-free outcome counters grouped by epic."""
        ha_mode = getattr(self._signal, "ha_mode", None)
        return {
            epic: {
                "evaluated": values.evaluated,
                "no_signal": values.no_signal,
                "market_closed_or_break": values.market_closed_or_break,
                "stale_or_incomplete": values.stale_or_incomplete,
                "refused": dict(values.refused),
                "entry": values.entry,
                "exit": values.exit,
                "last_no_signal_gate": values.last_no_signal_gate,
                "ha_mode": ha_mode if isinstance(ha_mode, str) else None,
            }
            for epic, values in self._outcomes.items()
        }

    def _outcome(self, cycle_id: str, action: str, reason: str) -> DemoOutcome:
        epic = self._last_epic or self._epic or "unknown"
        bar = self._last_bar
        if bar is not None:
            audit = {
                "at": bar.at.astimezone(UTC).isoformat(),
                "epic": bar.epic,
                "open": str(bar.open),
                "high": str(bar.high),
                "low": str(bar.low),
                "close": str(bar.close),
                "timeframe_minutes": bar.timeframe_minutes,
                "closed": bar.closed,
                "market_open": bar.market_open,
                "in_break": bar.in_break,
                "volume": str(bar.volume),
            }
            fingerprint = sha256(
                json.dumps(audit, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            self._journal_event(
                cycle_id,
                "decision",
                action=action,
                reason=reason,
                bar_fingerprint=fingerprint,
                **audit,
            )
        values = self._outcomes.setdefault(epic, self._blank_outcomes())
        values.evaluated += 1
        if reason == "no_signal":
            values.no_signal += 1
            gate = getattr(self._signal, "last_failure_gate", None)
            values.last_no_signal_gate = gate if isinstance(gate, str) else None
        elif reason == "market_closed_or_blackout":
            values.market_closed_or_break += 1
        elif reason in {"bar_not_closed", "feed_stale"}:
            values.stale_or_incomplete += 1
        elif reason in {"entry_submitted", "order_would_submit"}:
            values.entry += 1
        elif action == "REJECTED":
            values.refused[reason] = values.refused.get(reason, 0) + 1
        self._log_summary_if_due(epic, values)
        return DemoOutcome(action, reason, cycle_id)

    def _record_exit(self, epic: str) -> None:
        self._outcomes.setdefault(epic, self._blank_outcomes()).exit += 1

    def _log_summary_if_due(self, epic: str, values: _EpicOutcomes) -> None:
        hour = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        if self._last_summary_hour == hour:
            return
        self._last_summary_hour = hour
        LOGGER.info(
            "tai demo outcome summary epic=%s evaluated=%s no_signal=%s "
            "market_closed_or_break=%s stale_or_incomplete=%s refused=%s entry=%s exit=%s",
            epic,
            values.evaluated,
            values.no_signal,
            values.market_closed_or_break,
            values.stale_or_incomplete,
            values.refused,
            values.entry,
            values.exit,
        )


__all__ = [
    "ClosedBar",
    "DemoOutcome",
    "EXPERIMENT_LABEL",
    "TaiDemoRefused",
    "TaiInstrumentRules",
    "TaiDemoRunner",
    "TaiDemoSettings",
    "TaiSignal",
]
