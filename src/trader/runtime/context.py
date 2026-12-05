"""Fail-closed production inputs for the runtime Guardian.

The graph only supplies a proposal.  This module reads account, recorder,
position and instrument data and converts it to the typed Guardian inputs.  A
missing or stale value returns ``None`` so the approval boundary rejects the
proposal without inventing a market price, account baseline or size.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from trader.agents.graph import TradeIntent as GraphTradeIntent
from trader.data.instruments import InstrumentTerms
from trader.risk.guardian import (
    AccountState,
    MarketSnapshot,
    OpenPosition,
    SizingEstimate,
    TradeIntent,
)
from trader.risk.sizing import SizingDecision, SizingLimits, size_position
from trader.runtime.approval import GuardianInputs
from trader.runtime.calendar import trading_day, trading_week

LOGGER = logging.getLogger(__name__)


class ContextUnavailable(RuntimeError):
    """A required deterministic input is missing or stale."""


def _decimal(value: object, field: str, *, positive: bool = False) -> Decimal:
    try:
        result = Decimal(str(value))
    except (ArithmeticError, TypeError, ValueError):
        raise ContextUnavailable(f"{field} is unavailable") from None
    if not result.is_finite() or (positive and result <= 0):
        raise ContextUnavailable(f"{field} is unavailable")
    return result


def _aware(value: object, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ContextUnavailable(f"{field} timestamp is unavailable")
    return value.astimezone(UTC)


class AccountContextSource:
    """Normalize broker account data and durable journal baselines."""

    def __init__(
        self,
        broker: Any,
        journal: Any,
        *,
        clock: Callable[[], datetime],
        default_consecutive_losses: int | None = None,
        realized_pnl_provider: Callable[[datetime], Decimal] | None = None,
        cash_flow_provider: Callable[[datetime, datetime], Decimal] | None = None,
    ) -> None:
        self.broker = broker
        self.journal = journal
        self.clock = clock
        self.parallel_read_safe = bool(getattr(broker, "parallel_read_safe", False))
        # Neither the broker nor the baseline snapshot records a loss streak yet. A
        # deployment may declare a starting value; the default stays fail-closed.
        self.default_consecutive_losses = default_consecutive_losses
        self.realized_pnl_provider = realized_pnl_provider
        # Net non-trading cash flow (deposits positive, withdrawals negative) is
        # supplied from broker truth so it cannot look like a trading drawdown.
        self.cash_flow_provider = cash_flow_provider

    def __call__(self) -> AccountState:
        raw = self.broker.get_account()
        if not isinstance(raw, Mapping):
            raise ContextUnavailable("broker account is unavailable")

        equity = _decimal(raw.get("equity", raw.get("balance")), "equity", positive=True)
        snapshot = self._load_or_store_baseline(equity)

        def field(name: str, *, positive: bool = False) -> Decimal:
            baseline_name = {
                "day_start_equity": "day_equity",
                "week_start_equity": "week_equity",
            }.get(name, name)
            value = snapshot.get(baseline_name, raw.get(name))
            return _decimal(value, name, positive=positive)

        day_start = field("day_start_equity", positive=True)
        week_start = field("week_start_equity", positive=True)
        peak = field("peak_equity", positive=True)
        if self.realized_pnl_provider is not None:
            try:
                daily = self.realized_pnl_provider(trading_day(self.clock())[1])
                weekly = self.realized_pnl_provider(trading_week(self.clock())[1])
            except Exception:  # noqa: BLE001 - unavailable ledger data fails closed
                raise ContextUnavailable("account P&L is unavailable") from None
        else:
            daily = _decimal(raw.get("daily_pnl", equity - day_start), "daily_pnl")
            weekly = _decimal(raw.get("weekly_pnl", equity - week_start), "weekly_pnl")
        margin = field("margin_used")
        exposure = field("notional_exposure")
        orders = raw.get("orders_last_hour")
        if orders is None:
            orders = self._orders_last_hour()
        if not isinstance(orders, int) or isinstance(orders, bool) or orders < 0:
            raise ContextUnavailable("orders_last_hour is unavailable")
        consecutive = raw.get("consecutive_losses", snapshot.get("consecutive_losses"))
        if consecutive is None:
            consecutive = self.default_consecutive_losses
        if not isinstance(consecutive, int) or isinstance(consecutive, bool) or consecutive < 0:
            raise ContextUnavailable("consecutive_losses is unavailable")
        last_loss = raw.get("last_loss_at", snapshot.get("last_loss_at"))
        if last_loss is not None:
            if isinstance(last_loss, str):
                try:
                    last_loss = datetime.fromisoformat(last_loss)
                except ValueError:
                    raise ContextUnavailable("last_loss_at is unavailable") from None
            last_loss = _aware(last_loss, "last_loss_at")
        state = AccountState(
            equity=equity,
            day_start_equity=day_start,
            week_start_equity=week_start,
            peak_equity=peak,
            daily_pnl=daily,
            weekly_pnl=weekly,
            margin_used=margin,
            notional_exposure=exposure,
            orders_last_hour=orders,
            consecutive_losses=consecutive,
            last_loss_at=last_loss,
            paused=bool(raw.get("paused", False)),
            kill_switch_active=bool(raw.get("kill_switch_active", False)),
            drawdown_halt_active=bool(raw.get("drawdown_halt_active", False)),
        )
        return state

    def _load_or_store_baseline(self, equity: Decimal) -> Mapping[str, object]:
        """Load and atomically refresh the single durable P&L baseline store.

        The first observed equity seeds the Riyadh trading day and ISO week.  A restart
        reloads the same values, a new Riyadh day rolls only the day baseline, and
        the peak is retained and advanced monotonically.  Account context and
        :class:`PnlLossGuard` intentionally share this snapshot id/schema.
        """
        getter = getattr(self.journal, "get_snapshot", None)
        now = self.clock().astimezone(UTC)
        current_day, _day_start = trading_day(now)
        current_week, _week_start = trading_week(now)
        value = getter("runtime:pnl-baseline") if callable(getter) else None

        def stored(name: str) -> Decimal | None:
            if not isinstance(value, Mapping) or name not in value:
                return None
            try:
                result = Decimal(str(value[name]))
            except (ArithmeticError, TypeError, ValueError):
                return None
            return result if result.is_finite() and result > 0 else None

        day_start = (
            stored("day_equity") or stored("day_start_equity")
            if isinstance(value, Mapping)
            else None
        )
        week_start = (
            stored("week_equity") or stored("week_start_equity")
            if isinstance(value, Mapping)
            else None
        )
        peak = stored("peak_equity") if isinstance(value, Mapping) else None
        peak_at: datetime | None = None
        if isinstance(value, Mapping) and value.get("peak_at") is not None:
            raw_peak_at = value.get("peak_at")
            try:
                peak_at = _aware(
                    datetime.fromisoformat(raw_peak_at)
                    if isinstance(raw_peak_at, str)
                    else raw_peak_at,
                    "peak_at",
                )
            except ContextUnavailable:
                raise
        if not isinstance(value, Mapping) or value.get("day") != current_day:
            day_start = equity
        if not isinstance(value, Mapping) or value.get("week") != current_week:
            week_start = equity
        if peak is None:
            peak = equity
        elif self.cash_flow_provider is not None and peak_at is not None:
            # The stored peak is a mark at ``peak_at``.  Shift that mark by
            # deposits/withdrawals since then before comparing it with current
            # equity.  This preserves a trading loss while making cash movement
            # neutral to drawdown.
            start = peak_at or now
            if start >= now:
                # An old snapshot may not have a peak timestamp.  Seed the
                # timestamp now, but do not issue an empty broker interval.
                peak_at = now
            if start > now:
                raise ContextUnavailable("peak_at timestamp is unavailable")
            if start <= now:
                try:
                    flow = self.cash_flow_provider(start, now)
                    flow = Decimal(str(flow))
                except (ArithmeticError, RuntimeError, TypeError, ValueError):
                    raise ContextUnavailable("account cash flow is unavailable") from None
                if not flow.is_finite():
                    raise ContextUnavailable("account cash flow is unavailable")
                peak += flow
        peak = max(peak, equity)

        result: dict[str, object] = {
            "day": current_day,
            "week": current_week,
            "day_equity": str(day_start),
            "week_equity": str(week_start),
            "peak_equity": str(peak),
            "peak_at": now.isoformat(),
        }
        if isinstance(value, Mapping):
            for name in ("consecutive_losses", "last_loss_at"):
                if name in value:
                    result[name] = value[name]
        saver = getattr(self.journal, "save_snapshot", None)
        if not callable(saver):
            raise ContextUnavailable("runtime P&L baseline store is unavailable")
        try:
            saver("runtime:pnl-baseline", result)
        except Exception as exc:
            raise ContextUnavailable("runtime P&L baseline store is unavailable") from exc
        return result

    def _orders_last_hour(self) -> int:
        records = getattr(self.journal, "records", None)
        if not callable(records):
            raise ContextUnavailable("orders_last_hour is unavailable")
        start = self.clock().astimezone(UTC) - timedelta(hours=1)
        count = 0
        for row in records():
            if not isinstance(row, Mapping):
                continue
            stamp = row.get("submitted_at", row.get("reserved_at"))
            if stamp is None:
                continue
            try:
                when = _aware(
                    datetime.fromisoformat(stamp) if isinstance(stamp, str) else stamp,
                    "trade timestamp",
                )
            except ContextUnavailable:
                continue
            if when >= start and row.get("execution_state") in {"submitted", "reserved"}:
                count += 1
        return count


class MarketContextSource:
    """Build a fresh market snapshot from the recorder or an injected feed."""

    def __init__(
        self,
        recorder: object,
        *,
        clock: Callable[[], datetime],
        stale_after_seconds: float = 180.0,
        market_open: Callable[[str, datetime], bool | None] | None = None,
        in_break: Callable[[str, datetime], bool] | None = None,
    ) -> None:
        if stale_after_seconds <= 0:
            raise ValueError("stale_after_seconds must be positive")
        self.recorder = recorder
        self.clock = clock
        self.stale_after = timedelta(seconds=stale_after_seconds)
        self.market_open = market_open
        self.in_break = in_break

    def __call__(self, instrument: str) -> MarketSnapshot:
        getter = getattr(self.recorder, "latest_snapshot", None)
        if not callable(getter):
            getter = getattr(self.recorder, "latest_bar", None)
        if not callable(getter):
            raise ContextUnavailable("recorder market snapshot is unavailable")
        value = getter(instrument)
        if not isinstance(value, Mapping):
            raise ContextUnavailable("recorder market snapshot is unavailable")
        stamp = _aware(
            value.get("latest_data_at", value.get("timestamp", value.get("ts_utc"))),
            "latest_data_at",
        )
        age = self.clock().astimezone(UTC) - stamp
        if age < timedelta(0) or age > self.stale_after:
            raise ContextUnavailable("market data is stale")
        bid = _decimal(value.get("bid"), "bid", positive=True)
        ask = _decimal(value.get("ask"), "ask", positive=True)
        atr = _decimal(value.get("atr"), "atr", positive=True)
        if ask < bid:
            raise ContextUnavailable("market quote is inverted")
        opened = value.get("market_open")
        if opened is None and self.market_open is not None:
            opened = self.market_open(instrument, stamp)
        if not isinstance(opened, bool):
            raise ContextUnavailable("market_open is unavailable")
        paused = value.get("in_break")
        if paused is None and self.in_break is not None:
            paused = self.in_break(instrument, stamp)
        if not isinstance(paused, bool):
            raise ContextUnavailable("in_break is unavailable")
        ceiling = value.get("spread_ceiling")
        return MarketSnapshot(
            latest_data_at=stamp,
            market_open=opened,
            in_break=paused,
            bid=bid,
            ask=ask,
            atr=atr,
            spread_ceiling=_decimal(ceiling, "spread_ceiling", positive=True)
            if ceiling is not None
            else None,
        )


_CAPACITY_REASONS = frozenset(
    {
        "projected margin usage exceeds the configured limit",
        "projected effective leverage exceeds the configured limit",
    }
)


class SizingContextSource:
    """Call the deterministic risk sizer with broker instrument terms."""

    def __init__(
        self,
        terms_provider: Callable[[str], InstrumentTerms],
        limits: SizingLimits,
        *,
        account_currency: Callable[[AccountState], str],
        quote_rate_provider: Callable[[InstrumentTerms], Decimal | None] | None = None,
        sizer: Callable[..., SizingDecision] = size_position,
    ) -> None:
        self.terms_provider = terms_provider
        self.limits = limits
        self.account_currency = account_currency
        self.quote_rate_provider = quote_rate_provider
        self.sizer = sizer

    def _size(
        self,
        legacy: TradeIntent,
        terms: InstrumentTerms,
        account: AccountState,
        limits: SizingLimits,
        quote_rate: Decimal | None,
    ) -> SizingDecision:
        return self.sizer(
            legacy,
            terms,
            account_equity=account.equity,
            account_currency=self.account_currency(account),
            current_margin_used=account.margin_used,
            current_notional_exposure=account.notional_exposure,
            limits=limits,
            quote_to_account_rate=quote_rate,
        )

    def __call__(
        self, intent: GraphTradeIntent, account: AccountState, positions: tuple[OpenPosition, ...]
    ) -> SizingEstimate:
        del positions
        terms = self.terms_provider(intent.instrument)
        legacy = TradeIntent(
            instrument=intent.instrument,
            direction="buy" if intent.direction == "BUY" else "sell",
            entry_price=intent.entry_level,
            stop_loss=intent.stop_level,
            take_profit=intent.target_levels[0] if intent.target_levels else None,
        )
        quote_rate = (
            self.quote_rate_provider(terms) if self.quote_rate_provider is not None else None
        )
        limits = self.limits
        decision = self._size(legacy, terms, account, limits, quote_rate)
        # The sizer sizes on the risk budget alone and rejects when that size breaks the
        # margin or leverage limits.  With a tight stop that is nearly every entry, so scale
        # the risk budget down to what the limits allow and let the sizer re-check it.
        for _attempt in range(3):
            if decision.approved or decision.reason not in _CAPACITY_REASONS:
                break
            usage, leverage = (
                decision.projected_margin_usage_pct,
                decision.projected_effective_leverage,
            )
            ratios = [
                limit / value
                for limit, value in (
                    (limits.max_margin_usage_pct, usage),
                    (limits.max_effective_leverage, leverage),
                )
                if value is not None and value > 0
            ]
            if not ratios:
                break
            factor = min(min(ratios), Decimal(1)) * Decimal("0.98")
            limits = replace(limits, risk_per_trade_pct=limits.risk_per_trade_pct * factor)
            decision = self._size(legacy, terms, account, limits, quote_rate)
        size = decision.size
        risk = decision.estimated_risk
        margin = decision.margin_required
        leverage = decision.projected_effective_leverage
        if (
            not decision.approved
            or size is None
            or risk is None
            or margin is None
            or leverage is None
        ):
            raise ContextUnavailable(decision.reason or "position sizing rejected")
        # The sizer's leverage is the projected total (what is open plus this trade).  The Guardian
        # adds the account's open exposure itself, so hand it only this trade's notional or the open
        # exposure is counted twice and an entry is refused whenever another position is open.
        new_notional = max(leverage * account.equity - account.notional_exposure, Decimal(0))
        return SizingEstimate(size, risk, margin, new_notional)


class RuntimeContextProvider:
    """Combine production sources into one GuardianInputs callback."""

    def __init__(
        self,
        account: Callable[[], AccountState],
        market: Callable[[str], MarketSnapshot],
        sizing: Callable[
            [GraphTradeIntent, AccountState, tuple[OpenPosition, ...]], SizingEstimate
        ],
        positions: Callable[[], Sequence[OpenPosition]],
        *,
        stage_cap: Callable[[SizingEstimate], Decimal | None] | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.stage_cap = stage_cap
        self.account = account
        self.market = market
        self.sizing = sizing
        self.positions = positions
        self.clock = clock

    def __call__(self, _cycle_id: str, intent: GraphTradeIntent) -> GuardianInputs | None:
        try:
            # These are independent, read-only broker snapshots.  Fetching them
            # serially made every guarded TradingView entry wait behind multiple
            # REST round-trips.  Keep the pool bounded: account workers each get
            # their own executor, and the broker rate limiter still applies.
            parallel_reads = bool(
                getattr(self.account, "parallel_read_safe", False)
                and getattr(self.positions, "parallel_read_safe", False)
            )
            with ThreadPoolExecutor(max_workers=2, thread_name_prefix="guardian-read") as pool:
                if parallel_reads:
                    account_future = pool.submit(self.account)
                    positions_future = pool.submit(self.positions)
                    account = account_future.result()
                    positions = tuple(positions_future.result())
                else:
                    account = self.account()
                    positions = tuple(self.positions())
                # Preserve request-scoped read snapshots (for example the Tai
                # instrument rules fetched before the Guardian call) across the
                # pool boundary.  Without copying the context, the market task
                # lost the snapshot and issued another Capital.com market GET.
                sizing_context = copy_context()
                market_context = copy_context()
                sizing_future = pool.submit(
                    sizing_context.run, self.sizing, intent, account, positions
                )
                market_future = pool.submit(market_context.run, self.market, intent.instrument)
                sizing = sizing_future.result()
                market = market_future.result()
            return GuardianInputs(
                market=market,
                account=account,
                open_positions=positions,
                sizing=sizing,
                stage_size_cap=self.stage_cap(sizing) if self.stage_cap is not None else None,
                trade_quality_score=Decimal("1"),
                now=self.clock(),
            )
        except (
            ArithmeticError,
            ContextUnavailable,
            KeyError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
            # Say which input failed; Guardian otherwise only reports "context missing".
            LOGGER.warning("guardian context unavailable: %s: %s", type(exc).__name__, exc)
            return None


def position_source(
    broker: Any,
    *,
    valuation: Callable[[object], OpenPosition | None] | None = None,
) -> Callable[[], tuple[OpenPosition, ...]]:
    """Expose broker positions only when each has explicit risk valuations."""

    def read() -> tuple[OpenPosition, ...]:
        result: list[OpenPosition] = []
        for position in broker.get_positions():
            value = valuation(position) if valuation is not None else None
            if value is None:
                risk = getattr(position, "risk_amount", None)
                margin = getattr(position, "margin_required", None)
                exposure = getattr(position, "notional_exposure", None)
                if (
                    not isinstance(risk, Decimal)
                    or not isinstance(margin, Decimal)
                    or not isinstance(exposure, Decimal)
                ):
                    raise ContextUnavailable("position valuation is unavailable")
                value = OpenPosition(position.epic, risk, margin, exposure)
            result.append(value)
        return tuple(result)

    read.parallel_read_safe = bool(  # type: ignore[attr-defined]
        getattr(broker, "parallel_read_safe", False)
    )
    return read


__all__ = [
    "AccountContextSource",
    "ContextUnavailable",
    "MarketContextSource",
    "RuntimeContextProvider",
    "SizingContextSource",
    "position_source",
]
