"""Offline shadow-book matching for T-336.

This module is deliberately data-only: it accepts already-recorded shadow and
TradingView trade records and never receives a broker gateway or order manager.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Literal, NotRequired, TypedDict, cast
from zoneinfo import ZoneInfo

from trader.data.market_hours import MarketHours

MatchKind = Literal["matched", "alert_only", "shadow_only", "data_gap"]
EMA9_VWAP_VOLUME_SHORT_ID = "ema9_vwap_volume_short"
NATIVE_TAI_ID = "tai_native"
CAUSES = frozenset(
    {
        "higher_timeframe_repaint",
        "bar_timing",
        "data_feed_difference",
        "spread_or_slippage",
        "stop_distance_rule",
        "chain_state",
        "filter_threshold",
        "guardian_veto",
        "other",
    }
)


@dataclass(frozen=True, slots=True)
class ShadowCandidate:
    """A research candidate registered with the shadow book.

    Candidate registration is deliberately separate from ``ShadowSignal``:
    the EMA9/VWAP proposal has no validated stop and requires QQQ proxy volume,
    so it must be visible in reports without becoming an executable path.
    """

    candidate_id: str
    description: str
    status: Literal["active", "blocked"]
    blocker: str | None = None


SHADOW_CANDIDATES: tuple[ShadowCandidate, ...] = (
    ShadowCandidate(
        candidate_id=NATIVE_TAI_ID,
        description="native Tai signal",
        status="active",
    ),
    ShadowCandidate(
        candidate_id=EMA9_VWAP_VOLUME_SHORT_ID,
        description="NSXUSD 3m EMA9 crosses below NY-anchored VWAP with QQQ relative volume >= 1.5",
        status="blocked",
        blocker=(
            "research-only proposal has no validated stop/exit and the live Capital.com bar "
            "does not carry the QQQ proxy volume required by the rule"
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class ShadowTrade:
    trade_id: str
    epic: str
    direction: str
    opened_at: datetime
    entry: Decimal
    stop: Decimal
    targets: tuple[Decimal, Decimal, Decimal]
    total_r: Decimal | None = None
    pnl: Decimal | None = None


@dataclass(frozen=True, slots=True)
class AlertTrade:
    trade_id: str
    epic: str
    direction: str
    opened_at: datetime
    entry: Decimal
    stop: Decimal
    targets: tuple[Decimal, Decimal, Decimal]
    total_r: Decimal | None = None
    pnl: Decimal | None = None
    alert_id: str | None = None
    account: str | None = None


class ShadowSignal(TypedDict):
    signal_id: str
    epic: str
    direction: str
    signal_at: datetime
    stop: Decimal
    targets: tuple[Decimal, Decimal, Decimal]
    size: Decimal
    cost_per_unit: NotRequired[Decimal]
    tick_size: NotRequired[Decimal]
    # Optional correlation/observability fields copied from the alert row.
    cycle_id: NotRequired[str]
    alert_id: NotRequired[str]
    htf_snapshot: NotRequired[Mapping[str, object] | None]
    research_flags: NotRequired[Mapping[str, object]]


@dataclass(frozen=True, slots=True)
class TradeMatch:
    kind: MatchKind
    shadow_id: str | None
    alert_id: str | None
    entry_difference: Decimal | None = None
    stop_difference: Decimal | None = None
    cause: str | None = None
    unmatched_reason: str | None = None


@dataclass(frozen=True, slots=True)
class ShadowBar:
    opened_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    spread: Decimal = Decimal("0")
    tick_size: Decimal = Decimal("0")
    close: Decimal | None = None


@dataclass(frozen=True, slots=True)
class ShadowLegResult:
    target: int
    size: Decimal
    exit_price: Decimal
    exit_reason: str
    exited_at: datetime
    pnl: Decimal


@dataclass(frozen=True, slots=True)
class ShadowSimulation:
    entry: Decimal
    stop: Decimal
    legs: tuple[ShadowLegResult, ...]
    total_pnl: Decimal
    active_stop: Decimal | None = None
    last_bar_at: datetime | None = None
    breakeven_pending: bool = False


def forward_shadow_filter_flags(
    bars: Sequence[ShadowBar],
    signal_at: datetime,
) -> dict[str, object]:
    """Return the T-430 forward-shadow label without affecting execution."""
    ny = ZoneInfo("America/New_York")
    local = signal_at.astimezone(ny)
    opening_start_local = datetime(local.year, local.month, local.day, 9, 30, tzinfo=ny)
    opening_start = opening_start_local.astimezone(UTC)
    opening_end = opening_start + timedelta(minutes=30)
    opening = [bar for bar in bars if opening_start <= bar.opened_at < opening_end]
    # Only bars whose full interval has closed by signal_at may contribute.
    observed = [
        bar for bar in bars if bar.opened_at + timedelta(minutes=3) <= signal_at
    ]
    opening_high = max((bar.high for bar in opening), default=None)
    opening_low = min((bar.low for bar in opening), default=None)
    reference = observed[-1] if observed else None
    reference_close = (
        reference.close
        if reference is not None and reference.close is not None
        else reference.open
        if reference is not None
        else None
    )
    if opening_low is None or opening_high is None or reference_close is None:
        opening_position = "missing"
    elif reference_close < opening_low:
        opening_position = "below"
    elif reference_close > opening_high:
        opening_position = "above"
    else:
        opening_position = "inside"
    day = local.date()
    current_day = [bar for bar in bars if bar.opened_at.astimezone(ny).date() == day]
    prior = [bar for bar in bars if bar.opened_at.astimezone(ny).date() < day]
    first_open = current_day[0].open if current_day else None
    prior_close = (
        prior[-1].close
        if prior and prior[-1].close is not None
        else prior[-1].open
        if prior
        else None
    )
    if first_open is None or prior_close is None:
        overnight_gap = "missing"
    elif first_open > prior_close:
        overnight_gap = "up"
    elif first_open < prior_close:
        overnight_gap = "down"
    else:
        overnight_gap = "flat"
    return {
        "name": "t430_opening_range_below_exclude_overnight_up",
        "opening_range_position": opening_position,
        "overnight_gap": overnight_gap,
        "eligible": opening_position == "below" and overnight_gap != "up",
        "mode": "shadow_only",
    }


class T336ShadowBook:
    """File-only shadow book fed by closed native bars.

    The book deliberately owns no broker, order manager, or account client.  It
    can therefore be constructed beside the guarded Tai runner without creating
    an execution path.  ``enabled`` is controlled by the caller; the default
    wiring leaves it off until the owner accepts the review.
    """

    def __init__(
        self,
        *,
        epic: str,
        output_dir: str | Path,
        signal_provider: object,
        size: Decimal,
        cost_per_unit: Decimal = Decimal("0"),
        tick_size: Decimal = Decimal("0"),
        market_hours: MarketHours | None = None,
    ) -> None:
        if not epic.strip() or size <= 0:
            raise ValueError("epic and a positive shadow size are required")
        self.epic = epic.strip()
        self.signal_provider = signal_provider
        self.size = size
        self.cost_per_unit = cost_per_unit
        self.tick_size = tick_size
        self.market_hours = market_hours
        root = Path(output_dir)
        root.mkdir(parents=True, exist_ok=True)
        safe_epic = self.epic.replace("/", "_")
        self.output = root / f"{safe_epic}.jsonl"
        self.daily_card_path = root / f"{safe_epic}_daily.md"
        self._bars: list[ShadowBar] = []
        self._signals: dict[str, ShadowSignal] = {}
        self._alerts: list[AlertTrade] = []

    def _research_flags(self, signal_at: datetime) -> dict[str, object]:
        return forward_shadow_filter_flags(self._bars, signal_at)

    @property
    def bars(self) -> tuple[ShadowBar, ...]:
        return tuple(self._bars)

    @property
    def signals(self) -> tuple[ShadowSignal, ...]:
        return tuple(self._signals.values())

    def record_alert(self, trade: AlertTrade) -> None:
        """Record an already-journaled alert result; never submit or reconcile it."""

        self._alerts.append(trade)
        self._write_card()

    def on_signal(self, signal: object, bar: object) -> None:
        """Record a native signal observed by the guarded runner."""

        raw_signal = cast(Any, signal)
        raw_bar = cast(Any, bar)
        direction_obj = raw_signal.direction if hasattr(raw_signal, "direction") else None
        direction = direction_obj.value if direction_obj is not None else None
        if direction not in {"BUY", "SELL"}:
            return
        targets = tuple(raw_signal.targets or ()) if hasattr(raw_signal, "targets") else ()
        levels = tuple(targets) if len(targets) == 3 else tuple(raw_signal.levels())
        signal_at = raw_bar.at + timedelta(minutes=3)
        signal_id = f"{self.epic}:{signal_at.isoformat()}:{direction}"
        self._signals.setdefault(
            signal_id,
            {
                "signal_id": signal_id,
                "epic": self.epic,
                "direction": direction,
                "signal_at": signal_at,
                "stop": raw_signal.stop,
                "targets": levels,
                "size": self.size,
                "cost_per_unit": self.cost_per_unit,
                "tick_size": self.tick_size,
                "research_flags": self._research_flags(signal_at),
            },
        )
        self._run()

    def on_bar(self, bar: object) -> None:
        """Append one closed 3-minute bar and advance existing shadow rows."""

        raw_bar = cast(Any, bar)
        if not bool(raw_bar.closed if hasattr(raw_bar, "closed") else True):
            return
        stamp = raw_bar.at
        if self._bars and stamp <= self._bars[-1].opened_at:
            return
        self._bars.append(
            ShadowBar(
                opened_at=stamp,
                open=raw_bar.open,
                high=raw_bar.high,
                low=raw_bar.low,
                spread=Decimal("0"),
                tick_size=self.tick_size,
                close=getattr(raw_bar, "close", None),
            )
        )
        provider = self.signal_provider
        if callable(provider):
            signal = provider(bar)
            if signal is not None:
                self.on_signal(signal, bar)
        self._run()

    def _run(self) -> None:
        run_shadow_book(
            self._signals.values(),
            {self.epic: tuple(self._bars)},
            self.output,
            market_hours_by_epic={self.epic: self.market_hours}
            if self.market_hours is not None
            else None,
        )
        self._write_card()

    def _write_card(self) -> None:
        shadows: list[ShadowTrade] = []
        if self.output.exists():
            for line in self.output.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                    signal = self._signals.get(str(row["signal_id"]))
                    if signal is None:
                        continue
                    shadows.append(
                        ShadowTrade(
                            trade_id=str(row["signal_id"]),
                            epic=str(row["epic"]),
                            direction=signal["direction"],
                            opened_at=datetime.fromisoformat(str(row["entry_bar_at"])),
                            entry=Decimal(str(row["entry"])),
                            stop=Decimal(str(row["stop"])),
                            targets=signal["targets"],
                            pnl=Decimal(str(row.get("total_pnl", "0"))),
                        )
                    )
                except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                    continue
        write_daily_card(self.daily_card_path, match_trades(shadows, self._alerts))


def _process_shadow_bars(
    *,
    direction: str,
    entry: Decimal,
    stop: Decimal,
    targets: tuple[Decimal, Decimal, Decimal],
    size: Decimal,
    bars: Sequence[ShadowBar],
    cost_per_unit: Decimal,
    tick_size: Decimal,
    legs: Sequence[ShadowLegResult] = (),
    breakeven_pending: bool = False,
) -> tuple[tuple[ShadowLegResult, ...], Decimal, bool, datetime | None]:
    sign = Decimal("1") if direction == "BUY" else Decimal("-1")
    remaining_stop = stop
    move_stop_on_next_bar = breakeven_pending
    results = list(legs)
    for bar in bars:
        if move_stop_on_next_bar:
            remaining_stop = entry - tick_size if direction == "BUY" else entry + tick_size
            move_stop_on_next_bar = False
        active = [index for index in range(3) if index + 1 not in {leg.target for leg in results}]
        for index in active:
            target = targets[index]
            stop_hit = (
                bar.low <= remaining_stop if direction == "BUY" else bar.high >= remaining_stop
            )
            target_hit = bar.high >= target if direction == "BUY" else bar.low <= target
            if stop_hit:
                exit_price, reason = remaining_stop, "stop"
            elif target_hit:
                exit_price, reason = target, f"tp{index + 1}"
            else:
                continue
            leg_size = size * (Decimal("0.4"), Decimal("0.3"), Decimal("0.3"))[index]
            pnl = sign * (exit_price - entry) * leg_size - cost_per_unit * leg_size
            results.append(
                ShadowLegResult(index + 1, leg_size, exit_price, reason, bar.opened_at, pnl)
            )
            if index == 0 and reason == "tp1":
                move_stop_on_next_bar = True
    return (
        tuple(results),
        remaining_stop,
        move_stop_on_next_bar,
        (bars[-1].opened_at if bars else None),
    )


def simulate_shadow_trade(
    *,
    direction: str,
    signal_at: datetime,
    stop: Decimal,
    targets: tuple[Decimal, Decimal, Decimal],
    size: Decimal,
    bars: Sequence[ShadowBar],
    cost_per_unit: Decimal = Decimal("0"),
    tick_size: Decimal | None = None,
) -> ShadowSimulation:
    """Simulate one three-leg trade from the next closed-bar open.

    This function is intentionally pure and has no broker/order-manager
    parameter. It applies the demo split (40/30/30), charges the supplied
    costs, and moves the remaining stop to entry after TP1.
    """

    if direction not in {"BUY", "SELL"} or size <= 0:
        raise ValueError("direction must be BUY or SELL and size must be positive")
    entry_bar = next((bar for bar in bars if bar.opened_at >= signal_at), None)
    if entry_bar is None:
        raise ValueError("no next bar is available for the shadow entry")
    sign = Decimal("1") if direction == "BUY" else Decimal("-1")
    entry = entry_bar.open + sign * entry_bar.spread
    buffer = tick_size if tick_size is not None else entry_bar.tick_size
    if buffer < 0:
        raise ValueError("tick_size must be non-negative")
    results, active_stop, move_stop_on_next_bar, last_bar_at = _process_shadow_bars(
        direction=direction,
        entry=entry,
        stop=stop,
        targets=targets,
        size=size,
        bars=bars[bars.index(entry_bar) :],
        cost_per_unit=cost_per_unit,
        tick_size=buffer,
    )
    return ShadowSimulation(
        entry=entry,
        stop=stop,
        legs=results,
        total_pnl=sum((leg.pnl for leg in results), Decimal("0")),
        active_stop=active_stop,
        last_bar_at=last_bar_at,
        breakeven_pending=move_stop_on_next_bar,
    )


def _has_bar_gap(
    prior: datetime,
    current: datetime,
    market_hours: MarketHours | None,
) -> bool:
    """Return whether a missing interval crossed an open market session."""

    interval = timedelta(minutes=3)
    if current - prior <= interval:
        return False
    if market_hours is None:
        return True
    probe = prior + interval
    try:
        return market_hours.next_open(probe) < current
    except ValueError:
        return False


def _contiguous_prefix(
    bars: Sequence[ShadowBar],
    market_hours: MarketHours | None,
) -> tuple[tuple[ShadowBar, ...], bool]:
    """Keep bars through the first real gap, allowing scheduled closures."""

    if not bars:
        return (), False
    for index, (prior, current) in enumerate(zip(bars, bars[1:], strict=False), start=1):
        if _has_bar_gap(prior.opened_at, current.opened_at, market_hours):
            return tuple(bars[:index]), True
    return tuple(bars), False


def _open_duration(
    start: datetime,
    end: datetime,
    market_hours: MarketHours | None,
) -> timedelta:
    """Return elapsed open-session time between two aware timestamps."""

    if end <= start:
        return timedelta(0)
    if market_hours is None:
        return end - start
    cursor = start
    elapsed = timedelta(0)
    while cursor < end:
        if market_hours.is_open(cursor):
            try:
                segment_end = min(market_hours.next_close(cursor), end)
            except ValueError:
                break
            elapsed += segment_end - cursor
            cursor = segment_end
            continue
        try:
            next_open = market_hours.next_open(cursor)
        except ValueError:
            break
        if next_open >= end:
            break
        cursor = next_open
    return elapsed


def run_shadow_book(
    signals: Iterable[ShadowSignal],
    bars_by_epic: Mapping[str, Sequence[ShadowBar]],
    output: str | Path,
    *,
    market_hours_by_epic: Mapping[str, MarketHours] | None = None,
    data_gap_wait: timedelta = timedelta(minutes=15),
) -> tuple[ShadowSimulation, ...]:
    """Run idempotent, file-only shadow simulations; no gateway is accepted.

    A missing open-session bar is held as ``bar_gap`` while backfill may still
    arrive.  Once the newest observed bar is at least ``data_gap_wait`` beyond
    that missing bar, the row is closed as ``data_gap`` so it cannot remain
    pending forever or contaminate the P&L comparison.
    """

    if data_gap_wait < timedelta(0):
        raise ValueError("data_gap_wait must be non-negative")

    simulations: list[ShadowSimulation] = []
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rows: dict[str, dict[str, object]] = {}
    if destination.exists():
        for line in destination.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row_id = str(row.get("signal_id", f"legacy-{len(rows)}"))
            rows[row_id] = row
    for signal in signals:
        signal_id = signal["signal_id"]
        epic = str(signal["epic"])
        existing = rows.get(signal_id)
        metadata: dict[str, object] = {}
        for key in ("cycle_id", "alert_id"):
            value = signal.get(key)
            if value is not None:
                metadata[key] = str(value)
        if "htf_snapshot" in signal:
            snapshot = signal.get("htf_snapshot")
            metadata["htf_snapshot"] = dict(snapshot) if isinstance(snapshot, Mapping) else snapshot
        if "research_flags" in signal:
            flags = signal.get("research_flags")
            metadata["research_flags"] = dict(flags) if isinstance(flags, Mapping) else flags
        if existing is not None and metadata:
            # Preserve the exact alert correlation and snapshot on resumed rows.
            existing.update(metadata)
        bars = tuple(sorted(bars_by_epic[epic], key=lambda bar: bar.opened_at))
        if existing and existing.get("status") in {"complete", "data_gap"}:
            continue
        if existing and existing.get("status") == "open":
            stored_entry_at = existing.get("entry_bar_at")
            stored_last_at = existing.get("last_bar_at")
            if not isinstance(stored_entry_at, str) or not isinstance(stored_last_at, str):
                continue
            last_bar_at = datetime.fromisoformat(stored_last_at)
            new_bars = tuple(bar for bar in bars if bar.opened_at > last_bar_at)
            if not new_bars:
                continue
            market_hours = (market_hours_by_epic or {}).get(epic)
            gap_since: datetime | None
            if _has_bar_gap(last_bar_at, new_bars[0].opened_at, market_hours):
                contiguous_bars: tuple[ShadowBar, ...] = ()
                gap_detected = True
                gap_since = last_bar_at + timedelta(minutes=3)
            else:
                contiguous_bars, gap_detected = _contiguous_prefix(new_bars, market_hours)
                gap_since = (
                    contiguous_bars[-1].opened_at + timedelta(minutes=3)
                    if gap_detected and contiguous_bars
                    else last_bar_at + timedelta(minutes=3)
                    if gap_detected
                    else None
                )
            raw_legs = existing.get("legs")
            if not isinstance(raw_legs, list):
                continue
            legs = tuple(
                ShadowLegResult(
                    target=int(leg["target"]),
                    size=Decimal(str(leg["size"])),
                    exit_price=Decimal(str(leg["exit"])),
                    exit_reason=str(leg["reason"]),
                    exited_at=datetime.fromisoformat(str(leg["at"])),
                    pnl=Decimal(str(leg["pnl"])),
                )
                for leg in raw_legs
                if isinstance(leg, dict)
            )
            active_stop = Decimal(str(existing.get("active_stop", existing["stop"])))
            tick_size = Decimal(
                str(existing.get("tick_size", signal.get("tick_size") or new_bars[0].tick_size))
            )
            updated_legs, active_stop, pending, updated_last = _process_shadow_bars(
                direction=signal["direction"],
                entry=Decimal(str(existing["entry"])),
                stop=active_stop,
                targets=signal["targets"],
                size=signal["size"],
                bars=contiguous_bars,
                cost_per_unit=signal.get("cost_per_unit") or Decimal("0"),
                tick_size=tick_size,
                legs=legs,
                breakeven_pending=bool(existing.get("breakeven_pending", False)),
            )
            open_legs = [
                index for index in range(1, 4) if index not in {leg.target for leg in updated_legs}
            ]
            existing.update(
                {
                    "status": "complete" if not open_legs else "open",
                    "open_legs": open_legs,
                    "last_bar_at": updated_last.isoformat() if updated_last else stored_last_at,
                    "active_stop": str(active_stop),
                    "breakeven_pending": pending,
                    "tick_size": str(tick_size),
                    "total_pnl": str(sum((leg.pnl for leg in updated_legs), Decimal("0"))),
                    "legs": [
                        {
                            "target": leg.target,
                            "size": str(leg.size),
                            "exit": str(leg.exit_price),
                            "reason": leg.exit_reason,
                            "at": leg.exited_at.isoformat(),
                            "pnl": str(leg.pnl),
                        }
                        for leg in updated_legs
                    ],
                }
            )
            if gap_detected and open_legs:
                if gap_since is not None:
                    existing["gap_since"] = gap_since.isoformat()
                existing["reason"] = "bar_gap"
                newest_bar_at = new_bars[-1].opened_at
                if (
                    gap_since is not None
                    and _open_duration(gap_since, newest_bar_at, market_hours) >= data_gap_wait
                ):
                    existing["status"] = "data_gap"
                    existing["reason"] = "data_gap"
                    existing["data_gap_at"] = newest_bar_at.isoformat()
            else:
                existing.pop("reason", None)
                existing.pop("gap_since", None)
            continue
        entry_bar = next((bar for bar in bars if bar.opened_at >= signal["signal_at"]), None)
        if entry_bar is None:
            row = existing or {
                "signal_id": signal_id,
                "epic": epic,
                "status": "pending",
                "reason": "next_bar_not_closed",
                "pending_since": signal["signal_at"].isoformat(),
            }
            row.update(metadata)
            if bars:
                pending_since = datetime.fromisoformat(
                    str(row.get("pending_since", signal["signal_at"].isoformat()))
                )
                newest_bar_at = bars[-1].opened_at
                market_hours = (market_hours_by_epic or {}).get(epic)
                if _open_duration(pending_since, newest_bar_at, market_hours) >= data_gap_wait:
                    row.update(
                        {
                            "status": "data_gap",
                            "reason": "data_gap",
                            "data_gap_at": newest_bar_at.isoformat(),
                        }
                    )
            rows[signal_id] = row
            continue
        if entry_bar.opened_at - signal["signal_at"] > timedelta(minutes=3):
            row = existing or {
                "signal_id": signal_id,
                "epic": epic,
                "status": "pending",
                "reason": "entry_bar_missing",
                "pending_since": signal["signal_at"].isoformat(),
            }
            row.update(metadata)
            pending_since = datetime.fromisoformat(
                str(row.get("pending_since", signal["signal_at"].isoformat()))
            )
            market_hours = (market_hours_by_epic or {}).get(epic)
            # A signal immediately before a scheduled break/close can have its
            # next bar arrive more than one 3-minute interval later without any
            # missing feed data. Keep it pending with a truthful reason instead
            # of eventually misclassifying the scheduled closure as ``data_gap``.
            if market_hours is not None and not market_hours.is_open(
                signal["signal_at"] + timedelta(minutes=3)
            ):
                row["reason"] = "market_closed"
                rows[signal_id] = row
                continue
            newest_bar_at = bars[-1].opened_at
            if _open_duration(pending_since, newest_bar_at, market_hours) >= data_gap_wait:
                row.update(
                    {
                        "status": "data_gap",
                        "reason": "data_gap",
                        "data_gap_at": newest_bar_at.isoformat(),
                    }
                )
            rows[signal_id] = row
            continue
        try:
            market_hours = (market_hours_by_epic or {}).get(epic)
            simulation_bars, gap_detected = _contiguous_prefix(
                bars[bars.index(entry_bar) :], market_hours
            )
            simulation = simulate_shadow_trade(
                direction=signal["direction"],
                signal_at=signal["signal_at"],
                stop=signal["stop"],
                targets=signal["targets"],
                size=signal["size"],
                bars=simulation_bars,
                cost_per_unit=signal.get("cost_per_unit", Decimal("0")),
                tick_size=signal.get("tick_size"),
            )
        except ValueError as exc:
            if str(exc) != "no next bar is available for the shadow entry":
                raise
            if existing is None:
                rows[signal_id] = {
                    "signal_id": signal_id,
                    "epic": epic,
                    "status": "pending",
                    "reason": "next_bar_not_closed",
                    **metadata,
                }
            continue
        simulations.append(simulation)
        open_legs = [
            index for index in range(1, 4) if index not in {leg.target for leg in simulation.legs}
        ]
        rows[signal_id] = {
            "signal_id": signal_id,
            "epic": epic,
            **metadata,
            "status": "complete" if not open_legs else "open",
            "open_legs": open_legs,
            "entry_bar_at": entry_bar.opened_at.isoformat(),
            "entry": str(simulation.entry),
            "stop": str(simulation.stop),
            "active_stop": str(simulation.active_stop or simulation.stop),
            "last_bar_at": simulation.last_bar_at.isoformat()
            if simulation.last_bar_at
            else entry_bar.opened_at.isoformat(),
            "breakeven_pending": simulation.breakeven_pending,
            "tick_size": str(signal.get("tick_size") or entry_bar.tick_size),
            "total_pnl": str(simulation.total_pnl),
            "legs": [
                {
                    "target": leg.target,
                    "size": str(leg.size),
                    "exit": str(leg.exit_price),
                    "reason": leg.exit_reason,
                    "at": leg.exited_at.isoformat(),
                    "pnl": str(leg.pnl),
                }
                for leg in simulation.legs
            ],
        }
        if gap_detected and open_legs:
            rows[signal_id]["reason"] = "bar_gap"
    with NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as temp:
        for row in rows.values():
            temp.write(json.dumps(row) + "\n")
        temp_path = temp.name
    os.replace(temp_path, destination)
    return tuple(simulations)


def match_trades(
    shadows: Iterable[ShadowTrade],
    alerts: Iterable[AlertTrade],
    *,
    bar_window: timedelta = timedelta(minutes=3),
) -> tuple[TradeMatch, ...]:
    """Pair trades by epic, direction and nearest opening time within one bar.

    Each record is consumed at most once. Unmatched records are explicit rather
    than silently dropped, so the daily card can explain signal divergence.
    """

    shadow_rows = list(shadows)
    # One TradingView alert copied to multiple accounts is one signal for
    # matching. Keep the first row as the alert-level record; account-specific
    # results remain in the source journal for the detailed report.
    alert_by_id: dict[str, AlertTrade] = {}
    for alert in alerts:
        alert_by_id.setdefault(alert.alert_id or alert.trade_id, alert)
    alert_rows = list(alert_by_id.values())
    unused = set(range(len(shadow_rows)))
    matches: list[TradeMatch] = []
    eligible = sorted(
        (abs(shadow.opened_at - alert.opened_at), shadow_index, alert_index)
        for shadow_index, shadow in enumerate(shadow_rows)
        for alert_index, alert in enumerate(alert_rows)
        if shadow.epic == alert.epic
        and shadow.direction == alert.direction
        and abs(shadow.opened_at - alert.opened_at) <= bar_window
    )
    assigned_alerts: set[int] = set()
    for _gap, shadow_index, alert_index in eligible:
        if shadow_index not in unused or alert_index in assigned_alerts:
            continue
        unused.remove(shadow_index)
        assigned_alerts.add(alert_index)
        alert = alert_rows[alert_index]
        shadow = shadow_rows[shadow_index]
        matches.append(
            TradeMatch(
                "matched",
                shadow.trade_id,
                alert.trade_id,
                entry_difference=alert.entry - shadow.entry,
                stop_difference=alert.stop - shadow.stop,
            )
        )
    for alert_index, alert in enumerate(alert_rows):
        if alert_index not in assigned_alerts:
            matches.append(
                TradeMatch(
                    "alert_only",
                    None,
                    alert.trade_id,
                    cause="other",
                    unmatched_reason="no_shadow_within_bar",
                )
            )
    matches.extend(
        TradeMatch(
            "shadow_only",
            shadow_rows[index].trade_id,
            None,
            cause="other",
            unmatched_reason="no_alert_within_bar",
        )
        for index in sorted(unused, key=lambda item: shadow_rows[item].opened_at)
    )
    return tuple(matches)


def classify_cause(*, entry_difference: Decimal | None, stop_difference: Decimal | None) -> str:
    """Return a fixed, non-LLM cause label for a simple unmatched diff."""

    if entry_difference is None:
        return "other"
    if stop_difference is not None and stop_difference != 0:
        return "stop_distance_rule"
    if entry_difference != 0:
        return "spread_or_slippage"
    cause = "other"
    if cause not in CAUSES:
        return "other"
    return cause


def daily_card(matches: Iterable[TradeMatch]) -> dict[str, int | float]:
    rows = list(matches)
    matched = sum(row.kind == "matched" for row in rows)
    alerts = sum(row.kind == "alert_only" for row in rows)
    shadows = sum(row.kind == "shadow_only" for row in rows)
    data_gaps = sum(row.kind == "data_gap" for row in rows)
    total = matched + alerts + shadows
    return {
        "matched": matched,
        "alert_only": alerts,
        "shadow_only": shadows,
        "data_gap": data_gaps,
        "match_rate": (matched / total if total else 0.0),
    }


def write_daily_card(path: str | Path, matches: Iterable[TradeMatch]) -> dict[str, int | float]:
    """Write a stable Markdown card; no model-generated numbers are involved.

    Candidate registration is included in every card so a blocked research
    candidate cannot be mistaken for an absent shadow run or an executable
    strategy.
    """

    card = daily_card(matches)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        "# T-336 shadow-vs-TradingView daily card\n\n"
        f"- Matched: {card['matched']}\n"
        f"- Alert-only: {card['alert_only']}\n"
        f"- Shadow-only: {card['shadow_only']}\n"
        f"- Data gaps (excluded): {card['data_gap']}\n"
        f"- Match rate: {card['match_rate']:.1%}\n\n"
        "## Candidates\n"
        + "\n".join(
            (
                f"- {candidate.candidate_id}: {candidate.status} — "
                f"{candidate.description}"
                + (f"; blocker: {candidate.blocker}" if candidate.blocker else "")
            )
            for candidate in SHADOW_CANDIDATES
        )
        + "\n",
        encoding="utf-8",
    )
    return card
