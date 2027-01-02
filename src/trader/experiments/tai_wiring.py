"""Build-only wiring for the owner-directed Tai demo experiment.

The wiring in this module is deliberately deterministic and dependency injected.  It
can consume recorder minute bars and recorded broker metadata in tests without opening
a broker connection.  The production adapter is still guarded by the T-185 settings
gate and defaults to dry-run.
"""

from __future__ import annotations

import logging
import math
import time
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from trader.data.instruments import InstrumentDataError
from trader.data.resample import Candle
from trader.execution.brokers.base import Direction, OrderRequest
from trader.experiments.start_balance import StartBalanceStore
from trader.experiments.tai_demo import (
    MIN_SPREAD_TICKS,
    Alert,
    ClosedBar,
    Control,
    DemoOutcome,
    Journal,
    OrderManager,
    PositionGateway,
    TaiDemoRefused,
    TaiDemoRunner,
    TaiDemoSettings,
    TaiInstrumentRules,
    TaiSignal,
    _ManagedPosition,
)
from trader.reports.forward_bar_retention import ForwardBar, ForwardBarRetentionShadow

NY = ZoneInfo("America/New_York")
LOGGER = logging.getLogger(__name__)
EMA_PERIOD = 200
ADX_PERIOD = 14
SWING_LOOKBACK = 5
MAX_RISK_ATR = 2.0
MIN_EXTERNAL_STOP_ATR = Decimal("0.5")
VWAP_DISTANCE_ATR = 1.5
GROUP_BARS = 18
# A 54m group with at most two recorder holes still closes like TradingView's, which
# has every bar; a shorter group (session end, long outage) is not a full block.
GROUP_MIN_BARS = GROUP_BARS - 2
REFRESH_BARS = 12
HA_MODES = frozenset(("closed", "forming"))
EXPERIMENT_LABEL = "Tai port, owner-directed demo experiment, loosely matched to the owner"


@dataclass(frozen=True, slots=True)
class TaiMinuteBar:
    """A complete recorder minute bar used by the 3-minute builder."""

    at: datetime
    epic: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    market_open: bool = True
    in_break: bool = False
    complete: bool = True
    volume: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if self.at.tzinfo is None or self.at.utcoffset() is None:
            raise ValueError("minute timestamp must be timezone-aware")
        if self.at.second or self.at.microsecond:
            raise ValueError("minute timestamp must be on a minute boundary")
        if not self.epic.strip() or not self.complete:
            raise ValueError("minute bar must be complete and have an epic")
        values = (self.open, self.high, self.low, self.close)
        if any(
            not isinstance(value, Decimal) or not value.is_finite() or value <= 0
            for value in values
        ):
            raise ValueError("minute prices must be positive finite decimals")
        if not isinstance(self.volume, Decimal) or not self.volume.is_finite() or self.volume < 0:
            raise ValueError("minute volume must be a finite non-negative Decimal")
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("minute OHLC is invalid")


def _as_decimal(value: object, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite positive number") from exc
    if not result.is_finite() or result <= 0:
        raise ValueError(f"{field} must be a finite positive number")
    return result


def _minute_stamp(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("bar timestamps must be timezone-aware")
    return value.astimezone(UTC).replace(second=0, microsecond=0)


class ThreeMinuteBarBuilder:
    """Aggregate closed recorder minutes without filling gaps or partial buckets."""

    def __init__(
        self,
        epic: str,
        *,
        market_open: Callable[[datetime], bool] | None = None,
        in_break: Callable[[datetime], bool] | None = None,
    ) -> None:
        if not epic.strip():
            raise ValueError("epic must not be empty")
        self.epic = epic.strip()
        self._market_open = market_open or (lambda _at: True)
        self._in_break = in_break or (lambda _at: False)
        self._minutes: dict[datetime, TaiMinuteBar] = {}
        self._emitted: set[datetime] = set()

    def add(self, minute: TaiMinuteBar) -> ClosedBar | None:
        """Add one minute and emit a 3M bar only when all three minutes exist."""
        if minute.epic != self.epic:
            return None
        stamp = _minute_stamp(minute.at)
        self._minutes[stamp] = minute
        bucket = stamp - timedelta(minutes=stamp.minute % 3)
        expected = tuple(bucket + timedelta(minutes=offset) for offset in range(3))
        if bucket in self._emitted or any(item not in self._minutes for item in expected):
            return None
        members = tuple(self._minutes[item] for item in expected)
        if not all(item.complete for item in members):
            return None
        self._emitted.add(bucket)
        return ClosedBar(
            at=bucket,
            epic=self.epic,
            open=members[0].open,
            high=max(item.high for item in members),
            low=min(item.low for item in members),
            close=members[-1].close,
            timeframe_minutes=3,
            closed=True,
            market_open=all(self._market_open(item.at) and item.market_open for item in members),
            in_break=any(self._in_break(item.at) or item.in_break for item in members),
            volume=sum((item.volume for item in members), Decimal("0")),
        )

    def extend(self, minutes: Iterable[TaiMinuteBar]) -> tuple[ClosedBar, ...]:
        result: list[ClosedBar] = []
        for minute in sorted(minutes, key=lambda item: item.at):
            bar = self.add(minute)
            if bar is not None:
                result.append(bar)
        return tuple(result)

    @property
    def pending_minutes(self) -> tuple[datetime, ...]:
        return tuple(sorted(self._minutes))


def minute_bar_from_candle(
    candle: Candle,
    epic: str,
    *,
    market_open: bool = True,
    in_break: bool = False,
) -> TaiMinuteBar:
    """Convert the shared float candle type at the recorder boundary."""
    return TaiMinuteBar(
        at=_minute_stamp(candle.ts_utc),
        epic=epic,
        open=Decimal(str(candle.open)),
        high=Decimal(str(candle.high)),
        low=Decimal(str(candle.low)),
        close=Decimal(str(candle.close)),
        market_open=market_open,
        in_break=in_break,
        complete=candle.complete and candle.n_minutes == 1,
        volume=Decimal(str(candle.volume)),
    )


def _rma(values: Sequence[Any], period: int) -> tuple[float | None, ...]:
    result: list[float | None] = [None] * len(values)
    valid = [index for index, value in enumerate(values) if value is not None]
    if not valid or len(values) - valid[0] < period:
        return tuple(result)
    first = valid[0]
    current = math.fsum(float(values[index]) for index in range(first, first + period)) / period
    result[first + period - 1] = current
    for index in range(first + period, len(values)):
        value = values[index]
        if value is not None:
            current = (current * (period - 1) + float(value)) / period
            result[index] = current
    return tuple(result)


def _ema(values: Sequence[float], period: int) -> tuple[float | None, ...]:
    result: list[float | None] = [None] * len(values)
    if len(values) < period:
        return tuple(result)
    current = math.fsum(values[:period]) / period
    result[period - 1] = current
    alpha = 2.0 / (period + 1.0)
    for index in range(period, len(values)):
        current += alpha * (values[index] - current)
        result[index] = current
    return tuple(result)


def _true_range(bar: ClosedBar, previous_close: float | None) -> float:
    """Return one Wilder true-range value without rebuilding the full feature set."""
    high, low = float(bar.high), float(bar.low)
    if previous_close is None:
        return high - low
    return max(high - low, abs(high - previous_close), abs(low - previous_close))


def _seed_atr(bars: Sequence[ClosedBar]) -> float | None:
    """Seed the ATR used by TradingView alerts with one linear pass over the lake."""
    if len(bars) < ADX_PERIOD:
        return None
    previous: float | None = None
    current: float | None = None
    for index, bar in enumerate(bars):
        value = _true_range(bar, previous)
        previous = float(bar.close)
        if index == ADX_PERIOD - 1:
            current = (
                sum(
                    _true_range(item, float(bars[item_index - 1].close) if item_index else None)
                    for item_index, item in enumerate(bars[:ADX_PERIOD])
                )
                / ADX_PERIOD
            )
        elif index >= ADX_PERIOD and current is not None:
            current = (current * (ADX_PERIOD - 1) + value) / ADX_PERIOD
    return current


def _features(bars: Sequence[ClosedBar], *, ha_mode: str = "closed") -> dict[str, tuple[Any, ...]]:
    if ha_mode not in HA_MODES:
        raise ValueError(f"ha_mode must be one of {sorted(HA_MODES)}")
    closes = [float(bar.close) for bar in bars]
    highs = [float(bar.high) for bar in bars]
    lows = [float(bar.low) for bar in bars]
    true_ranges: list[float] = []
    prior: float | None = None
    for high, low, close in zip(highs, lows, closes, strict=True):
        true_ranges.append(
            max(high - low, abs(high - prior), abs(low - prior))
            if prior is not None
            else high - low
        )
        prior = close
    plus = [0.0]
    minus = [0.0]
    for previous_high, previous_low, high, low in zip(
        highs[:-1], lows[:-1], highs[1:], lows[1:], strict=True
    ):
        up, down = high - previous_high, previous_low - low
        plus.append(up if up > down and up > 0 else 0.0)
        minus.append(down if down > up and down > 0 else 0.0)
    smooth_tr, smooth_plus, smooth_minus = (
        _rma(true_ranges, ADX_PERIOD),
        _rma(plus, ADX_PERIOD),
        _rma(minus, ADX_PERIOD),
    )
    plus_di: list[float | None] = [None] * len(bars)
    minus_di: list[float | None] = [None] * len(bars)
    dx: list[float | None] = [None] * len(bars)
    for index, tr in enumerate(smooth_tr):
        if tr is None or smooth_plus[index] is None or smooth_minus[index] is None:
            continue
        if tr <= 0:
            plus_di[index] = minus_di[index] = dx[index] = 0.0
            continue
        p = 100.0 * float(smooth_plus[index] or 0.0) / tr
        m = 100.0 * float(smooth_minus[index] or 0.0) / tr
        plus_di[index], minus_di[index] = p, m
        dx[index] = 0.0 if p + m <= 0 else 100.0 * abs(p - m) / (p + m)
    anchor_keys: list[datetime | None] = []
    for bar in bars:
        local = bar.at.astimezone(NY)
        if local.hour == 17:
            anchor_keys.append(None)
            continue
        start = datetime(local.year, local.month, local.day, 18, tzinfo=NY)
        if local.hour < 18:
            start -= timedelta(days=1)
        anchor_keys.append(start.astimezone(UTC))
    vwap: list[float | None] = []
    current: datetime | None = None
    weighted = volume = equal_sum = 0.0
    equal_count = 0
    for bar, key in zip(bars, anchor_keys, strict=True):
        if key != current:
            current, weighted, volume, equal_sum, equal_count = key, 0.0, 0.0, 0.0, 0
        typical = (float(bar.high) + float(bar.low) + float(bar.close)) / 3.0
        volume_value = float(bar.volume)
        if volume_value > 0:
            weighted += typical * volume_value
            volume += volume_value
            vwap.append(weighted / volume)
        else:
            # The recorder does not carry volume.  Equal weighting is the
            # deterministic fallback used by the diagnostic port for zero volume.
            equal_sum += typical
            equal_count += 1
            vwap.append(equal_sum / equal_count)
    ha_open: list[Any] = [None] * len(bars)
    ha_close: list[Any] = [None] * len(bars)
    groups: dict[tuple[datetime, int], list[int]] = defaultdict(list)
    for index, bar in enumerate(bars):
        local = bar.at.astimezone(NY)
        if local.hour == 17:
            continue
        session_date = local.date() if local.hour >= 18 else local.date() - timedelta(days=1)
        origin = datetime(
            session_date.year, session_date.month, session_date.day, 18, tzinfo=NY
        ).astimezone(UTC)
        elapsed = max(0, int((bar.at - origin).total_seconds() // 60))
        groups[(origin, elapsed // 54)].append(index)
    previous: tuple[float, float] | None = None
    for indices in groups.values():
        complete = len(indices) >= GROUP_MIN_BARS
        if ha_mode == "closed":
            # request.security(..., lookahead_off) exposes the completed prior
            # 54m value throughout the current group. This is the deterministic
            # backtest mode and preserves the pre-existing port behavior.
            if previous is not None:
                for index in indices:
                    ha_open[index], ha_close[index] = previous
            if not complete:
                continue
            raw_open, raw_close = float(bars[indices[0]].open), float(bars[indices[-1]].close)
            final_close = (
                raw_open
                + max(float(bars[i].high) for i in indices)
                + min(float(bars[i].low) for i in indices)
                + raw_close
            ) / 4.0
            open_price = (
                (raw_open + raw_close) / 2.0
                if previous is None
                else (previous[0] + previous[1]) / 2.0
            )
            previous = open_price, final_close
            continue

        # In realtime Pine request.security returns the developing higher-timeframe
        # value. Build the same prefix for each closed 3m bar so a live signal can
        # occur before the 54m group closes. Only a complete group advances the
        # confirmed state used as the next group's Heikin-Ashi open.
        for position, index in enumerate(indices):
            prefix = indices[: position + 1]
            raw_open, raw_close = float(bars[prefix[0]].open), float(bars[prefix[-1]].close)
            ha_open[index] = (
                (raw_open + raw_close) / 2.0
                if previous is None
                else (previous[0] + previous[1]) / 2.0
            )
            ha_close[index] = (
                raw_open
                + max(float(bars[i].high) for i in prefix)
                + min(float(bars[i].low) for i in prefix)
                + raw_close
            ) / 4.0
        if complete:
            raw_open, raw_close = float(bars[indices[0]].open), float(bars[indices[-1]].close)
            previous = (
                (raw_open + raw_close) / 2.0
                if previous is None
                else (previous[0] + previous[1]) / 2.0,
                (
                    raw_open
                    + max(float(bars[i].high) for i in indices)
                    + min(float(bars[i].low) for i in indices)
                    + raw_close
                )
                / 4.0,
            )
    buy = [False] * len(bars)
    sell = [False] * len(bars)
    for index in range(1, len(bars)):
        po, pc, co, cc = ha_open[index - 1], ha_close[index - 1], ha_open[index], ha_close[index]
        if None in (po, pc, co, cc):
            continue
        buy[index] = bool(pc <= po and cc > co)
        sell[index] = bool(pc >= po and cc < co)
    atr = _rma(true_ranges, ADX_PERIOD)
    return {
        "ema": _ema(closes, EMA_PERIOD),
        "atr": atr,
        "adx": _rma(dx, ADX_PERIOD),
        "plus_di": tuple(plus_di),
        "minus_di": tuple(minus_di),
        "vwap": tuple(vwap),
        "ha_open": tuple(ha_open),
        "ha_close": tuple(ha_close),
        "buy": tuple(buy),
        "sell": tuple(sell),
    }


@dataclass(slots=True)
class _VirtualTrade:
    """The indicator's own simulated position (T-223).

    The Pine script tracks a simulated trade on every chart, whether or not the owner
    takes it.  Refresh entries are allowed 12 bars after *that* trade exits, so the
    runtime must follow the same chain to know when a refresh is possible.  Management
    mirrors the T-162 port: targets are tested first, TP1/TP2 move the stop to entry.
    """

    direction: Direction
    entry: float
    risk: float
    active_stop: float
    highest: int = 0

    def manage(self, high: float, low: float) -> bool:
        """Apply one closed bar; return True when the simulated trade has closed."""
        long = self.direction is Direction.BUY
        hit_stop = low <= self.active_stop if long else high >= self.active_stop

        def reached(multiple: int) -> bool:
            if long:
                return high >= self.entry + self.risk * multiple
            return low <= self.entry - self.risk * multiple

        hit1, hit2, hit3 = reached(1), reached(2), reached(3)
        if hit3:
            return True
        # Pine: `hitTP2 and highestTarget < 2`.  Once TP2 is booked a later bar that still
        # touches the TP2 level must fall through to the break-even exit check.
        if hit2 and self.highest < 2:
            self.highest, self.active_stop = 2, self.entry
            return False
        if self.highest == 0 and hit1:
            self.highest, self.active_stop = 1, self.entry
            return False
        return hit_stop


_EPIC_ALIASES = (
    frozenset({"NSXUSD", "NAS100", "US100"}),
    frozenset({"GOLD", "XAUUSD", "XAU"}),
)


def epic_aliases(epic: str) -> frozenset[str]:
    """Names the recorder may use for one instrument (configured symbol or broker epic)."""
    for group in _EPIC_ALIASES:
        if epic in group:
            return group
    return frozenset({epic})


class TaiSignalProvider:
    """Pure, session-anchored copy of the T-162 Tai signal gates."""

    def __init__(
        self,
        history: Iterable[ClosedBar] = (),
        *,
        minimum_history: int = 300,
        ha_mode: str = "closed",
    ) -> None:
        if minimum_history < EMA_PERIOD:
            raise ValueError("minimum_history must support EMA200 warmup")
        if ha_mode not in HA_MODES:
            raise ValueError(f"ha_mode must be one of {sorted(HA_MODES)}")
        self.minimum_history = minimum_history
        self._ha_mode = ha_mode
        # Keep the complete available series.  The closed T-162 port seeds EMA200
        # from the first 200 bars in its input and then carries that state forward.
        # Truncating this deque at 600 bars reseeded EMA200 (and the recursive
        # indicators) whenever a long-running session crossed the cutoff, which
        # made the runtime disagree with the port at otherwise identical bars.
        self._bars: deque[ClosedBar] = deque(history)
        # TradingView mode does not need the full local signal feature set on every
        # bar, but external alerts still need a current ATR and recent structure bars.
        # Seed ATR once from the lake, then update it in O(1) as new bars arrive.
        seed = _seed_atr(tuple(self._bars))
        self._latest_atr: Decimal | None = Decimal(str(seed)) if seed is not None else None
        # Retained only for the additive loss-autopsy record.  It never drives
        # signal decisions or broker requests.
        self._latest_indicators: dict[str, object] = {}
        self._last_exit_at: datetime | None = None
        self._last_failure_gate: str | None = None
        # T-223: virtual trade chain.  Rebuilt deterministically from the bars (no
        # persistence needed); index of the next bar the chain has not yet processed.
        self._chain_next = 0
        self._chain_trade: _VirtualTrade | None = None
        self._chain_last_exit_index: int | None = None

    @property
    def last_failure_gate(self) -> str | None:
        """Return the most recent gate that prevented a signal."""
        return self._last_failure_gate

    @property
    def last_exit_at(self) -> datetime | None:
        """Return the persisted exit anchor used by the refresh trigger."""
        return self._last_exit_at

    @property
    def ha_mode(self) -> str:
        """Return the higher-timeframe Heikin-Ashi evaluation mode."""
        return self._ha_mode

    def note_exit(self, at: datetime) -> None:
        """Anchor the refresh countdown after a position closes."""
        self._last_exit_at = _minute_stamp(at)

    def restore_exit(self, at: datetime | None) -> None:
        """Restore the refresh anchor from the T-191 position state."""
        self._last_exit_at = _minute_stamp(at) if at is not None else None

    @classmethod
    def from_lake(
        cls,
        lake_root: str | Path,
        epic: str,
        *,
        minimum_history: int = 300,
        ha_mode: str = "closed",
        lookback_days: int | None = None,
    ) -> TaiSignalProvider:
        """Load recent 1m bid/ask mid bars and aggregate them for warm-up."""
        try:
            import pyarrow.parquet as pq  # type: ignore[import-untyped]
        except ImportError as exc:  # pragma: no cover - supplied by the runtime image
            raise RuntimeError("pyarrow is required to warm the Tai signal provider") from exc
        by_stamp: dict[datetime, dict[str, Mapping[str, Any]]] = defaultdict(dict)
        root = Path(lake_root) / epic / "1m_capital"
        paths = tuple(root.glob("**/*.parquet"))
        # The recorder stores by configured symbol (for example NAS100),
        # while this provider is keyed by the broker epic (for example NSXUSD).
        # Search the complete lake when those names differ so warm-up cannot
        # silently start empty.
        if not paths:
            paths = tuple(Path(lake_root).glob("*/1m_capital/*/*.parquet"))
        if lookback_days is not None:
            if lookback_days <= 0:
                raise ValueError("lookback_days must be positive")
            now = datetime.now(UTC)
            start = now - timedelta(days=lookback_days)
            lower = (start.year, start.month)
            upper = (now.year, now.month)

            def in_window(path: Path) -> bool:
                try:
                    key = (int(path.parent.name), int(path.stem))
                except ValueError:
                    return True
                return lower <= key <= upper

            paths = tuple(path for path in paths if in_window(path))
        for path in paths:
            try:
                rows = pq.read_table(
                    path,
                    columns=["epic", "ts_utc", "side", "open", "high", "low", "close"],
                ).to_pylist()
            except (OSError, ValueError):
                continue
            for row in rows:
                stamp = row.get("ts_utc")
                side = row.get("side")
                recorded_epic = row.get("epic")
                if (
                    isinstance(stamp, datetime)
                    and side in {"bid", "ask"}
                    and (not recorded_epic or recorded_epic in epic_aliases(epic))
                ):
                    by_stamp[stamp.astimezone(UTC).replace(second=0, microsecond=0)][side] = row
        minutes = []
        for stamp, sides in sorted(by_stamp.items()):
            bid, ask = sides.get("bid"), sides.get("ask")
            if bid is None or ask is None:
                continue
            minutes.append(
                TaiMinuteBar(
                    stamp,
                    epic,
                    Decimal(str((bid["open"] + ask["open"]) / 2)),
                    Decimal(str((bid["high"] + ask["high"]) / 2)),
                    Decimal(str((bid["low"] + ask["low"]) / 2)),
                    Decimal(str((bid["close"] + ask["close"]) / 2)),
                )
            )
        builder = ThreeMinuteBarBuilder(epic)
        bars = builder.extend(minutes)
        # Retain the full lake series so a restart resumes the same EMA/HA/ADX
        # state as the closed port.  ``minimum_history`` is a readiness gate, not
        # a truncation boundary; the feed tailer starts after the final bar below.
        return cls(bars, minimum_history=minimum_history, ha_mode=ha_mode)

    def external_signal(
        self,
        direction: Direction,
        rules: TaiInstrumentRules,
        now: datetime | None = None,
        reference: Decimal | None = None,
        entry: Decimal | None = None,
        stop: Decimal | None = None,
        targets: Sequence[Decimal] = (),
    ) -> TaiSignal:
        """Build the entry for a signal decided elsewhere (the owner's TradingView alert).

        Entry is the live quote.  The stop is the indicator's own structure stop: the
        extreme of the five closed bars before the signal bar, plus or minus 0.20 ATR.
        """
        buy = direction is Direction.BUY
        quote = rules.ask if buy else rules.bid
        if quote is None or quote <= 0:
            raise ValueError("broker quote is unavailable")
        explicit_plan = entry is not None or stop is not None or bool(targets)
        if explicit_plan:
            if entry is None or stop is None:
                raise ValueError("TradingView plan requires entry and stop")
            if len(targets) > 3:
                raise ValueError("TradingView plan supports at most three targets")
            explicit_tick = rules.tick_size or Decimal("0")
            external_atr = self.latest_atr
            if external_atr is None or external_atr <= 0:
                raise ValueError("ATR is not ready for an external signal")
            if abs(entry - stop) < MIN_EXTERNAL_STOP_ATR * external_atr:
                raise ValueError("TradingView stop is tighter than the configured ATR floor")
            drift_limit = max(
                abs(entry - stop) * Decimal("0.25"),
                explicit_tick * MIN_SPREAD_TICKS,
            )
            if abs(quote - entry) > drift_limit:
                raise ValueError(
                    "TradingView entry drift exceeds the allowed stop-distance tolerance"
                )
            if (buy and stop >= quote) or (not buy and stop <= quote):
                raise ValueError("TradingView stop is already through the live broker quote")
            if any(
                (buy and target <= quote) or (not buy and target >= quote) for target in targets
            ):
                raise ValueError("TradingView target is already through the live broker quote")
            explicit_stop, widened = self._stop_at_broker_minimum(direction, quote, stop, rules)
            if widened:
                raise ValueError("TradingView stop is inside the broker minimum distance")
            if explicit_tick > 0:
                explicit_stop = (
                    (explicit_stop / explicit_tick).to_integral_value(rounding=ROUND_FLOOR)
                    if buy
                    else (explicit_stop / explicit_tick).to_integral_value(rounding=ROUND_CEILING)
                ) * explicit_tick
                explicit_targets = tuple(
                    (target / explicit_tick).to_integral_value(rounding=ROUND_HALF_UP)
                    * explicit_tick
                    for target in targets
                )
            else:
                explicit_targets = tuple(targets)
            return TaiSignal(
                direction,
                quote,
                explicit_stop,
                explicit_targets,
                note=f"TradingView explicit plan; live quote {quote} vs alert entry {entry}",
            )
        atr = self.latest_atr
        if atr is None or atr <= 0:
            raise ValueError("ATR is not ready for an external signal")
        moment = (now or datetime.now(UTC)).astimezone(UTC).replace(second=0, microsecond=0)
        signal_bar_start = moment - timedelta(minutes=moment.minute % 3) - timedelta(minutes=3)
        previous = [bar for bar in self._bars if bar.at < signal_bar_start][-SWING_LOOKBACK:]
        if len(previous) < SWING_LOOKBACK:
            raise ValueError("not enough closed bars before the signal bar")
        buffer = atr * Decimal("0.20")
        stop = (
            min(bar.low for bar in previous) - buffer
            if buy
            else (max(bar.high for bar in previous) + buffer)
        )
        note = ""
        if (buy and stop >= quote) or (not buy and stop <= quote):
            # Price already moved past the structure level (a fast move, or a late feed).
            # The owner's signal still trades: stop one ATR from the entry, and say so.
            stop = quote - atr if buy else quote + atr
            note = "structure stop was on the wrong side of price; stop set 1 ATR from entry"
        tick = rules.tick_size
        # Targets follow TradingView's own 1R/2R/3R from the indicator's structure stop, so they are
        # worked out before the stop is moved out to the broker's minimum distance.
        anchored = self._tradingview_targets(direction, quote, stop, atr, rules, reference)
        if anchored is not None and not note:
            note = f"targets follow TradingView's close {anchored[0]}"
        stop, widened = self._stop_at_broker_minimum(direction, quote, stop, rules)
        if widened:
            note = (note + "; " if note else "") + widened
        if tick is None or tick <= 0:
            return TaiSignal(direction, quote, stop, anchored[1] if anchored else (), note=note)
        # Whole ticks only: the stop is never tighter than the indicator's, the targets are
        # the nearest tick, so Telegram and the order show the same clean prices.
        stop = (
            (stop / tick).to_integral_value(rounding=ROUND_FLOOR)
            if buy
            else (stop / tick).to_integral_value(rounding=ROUND_CEILING)
        ) * tick
        sign = 1 if buy else -1
        if anchored is not None:
            targets = tuple(
                (level / tick).to_integral_value(rounding=ROUND_HALF_UP) * tick
                for level in anchored[1]
            )
        else:
            risk = abs(quote - stop)
            targets = tuple(
                ((quote + sign * risk * multiple) / tick).to_integral_value(rounding=ROUND_HALF_UP)
                * tick
                for multiple in (1, 2, 3)
            )
        if any(target <= 0 for target in targets):
            return TaiSignal(direction, quote, stop, note=note)
        return TaiSignal(direction, quote, stop, targets, note)

    @staticmethod
    def _stop_at_broker_minimum(
        direction: Direction, quote: Decimal, stop: Decimal, rules: TaiInstrumentRules
    ) -> tuple[Decimal, str]:
        """Move a structure stop out to the broker's minimum distance, so the signal still trades.

        Capital.com measures a stop from the quote on the other side of the spread (the ask for a
        SELL, the bid for a BUY) and refuses one that is closer than its minimum, which the old
        check against the entry price missed by about one spread.  The stop is moved only as far
        as the broker needs, plus one tick.  If that would more than double the structure
        distance the signal is refused with a clear reason instead.
        """
        minimum = rules.min_stop_distance
        buy = direction is Direction.BUY
        measured_from = rules.bid if buy else rules.ask
        if minimum is None or minimum <= 0 or measured_from is None or measured_from <= 0:
            return stop, ""
        margin = rules.tick_size or Decimal(0)
        needed = measured_from - minimum - margin if buy else measured_from + minimum + margin
        if (buy and stop <= needed) or (not buy and stop >= needed):
            return stop, ""
        if abs(quote - needed) > 2 * abs(quote - stop):
            raise ValueError(
                "the broker's minimum stop distance is more than twice the structure stop"
            )
        return needed, f"stop widened from {stop} to {needed} to meet the broker's minimum distance"

    @staticmethod
    def _tradingview_targets(
        direction: Direction,
        quote: Decimal,
        stop: Decimal,
        atr: Decimal,
        rules: TaiInstrumentRules,
        reference: Decimal | None,
    ) -> tuple[Decimal, tuple[Decimal, Decimal, Decimal]] | None:
        """TP1-3 at the prices TradingView's own trade would use, when they are usable.

        TradingView measures 1R/2R/3R from its signal close to the structure stop.  The
        bot's entry can differ by a few points; copying the indicator's target prices keeps
        the partial exits at the same market events.  Anything odd falls back to the bot's
        own R multiples.
        """
        if reference is None or not reference.is_finite() or reference <= 0:
            return None
        buy = direction is Direction.BUY
        if (buy and reference <= stop) or (not buy and reference >= stop):
            return None
        if abs(reference - quote) > 3 * atr:
            return None
        risk = abs(reference - stop)
        sign = 1 if buy else -1
        levels = tuple(reference + sign * risk * multiple for multiple in (1, 2, 3))
        gap = rules.min_limit_distance or ((rules.tick_size or Decimal(0)) * 2)
        first = levels[0]
        if (buy and first <= quote + gap) or (not buy and first >= quote - gap):
            return None  # TP1 is already behind or on top of the live price
        return reference, (levels[0], levels[1], levels[2])

    @property
    def history(self) -> tuple[ClosedBar, ...]:
        return tuple(self._bars)

    @property
    def warmup_ready(self) -> bool:
        return len(self._bars) >= self.minimum_history

    @property
    def warmup_bars(self) -> int:
        return len(self._bars)

    @property
    def latest_atr(self) -> Decimal | None:
        """ATR of the last evaluated bar, used as the Guardian's volatility input."""
        return getattr(self, "_latest_atr", None)

    def retention_snapshot(self) -> dict[str, object]:
        """Return JSON-safe signal-bar and indicator context for trade retention."""
        if not self._bars:
            return {"signal_bar": None, "indicators": dict(self._latest_indicators)}
        bar = self._bars[-1]
        return {
            "signal_bar": {
                "at": bar.at.astimezone(UTC).isoformat(),
                "epic": bar.epic,
                "timeframe_minutes": bar.timeframe_minutes,
                "open": str(bar.open),
                "high": str(bar.high),
                "low": str(bar.low),
                "close": str(bar.close),
                "volume": str(bar.volume),
                "closed": bar.closed,
            },
            "indicators": dict(self._latest_indicators),
        }

    def update_only(self, bar: ClosedBar) -> None:
        """Append a bar without running the local signal/HA feature pipeline.

        When ``TAI_SIGNAL_SOURCE=tradingview`` the local signal is deliberately ignored,
        so rebuilding EMA/ADX/VWAP/Heikin-Ashi over the entire lake is wasted work.  Keep
        only the state external alerts need: recent bars for the structure stop and the
        rolling ATR used for targets.
        """
        previous_close = float(self._bars[-1].close) if self._bars else None
        value = _true_range(bar, previous_close)
        self._bars.append(bar)
        if self._latest_atr is None:
            seed = _seed_atr(tuple(self._bars))
            if seed is not None:
                self._latest_atr = Decimal(str(seed))
            self._latest_indicators = {"atr": str(self._latest_atr) if self._latest_atr else None}
            return
        current = float(self._latest_atr)
        self._latest_atr = Decimal(str((current * (ADX_PERIOD - 1) + value) / ADX_PERIOD))
        self._latest_indicators = {"atr": str(self._latest_atr)}

    def __call__(self, bar: ClosedBar) -> TaiSignal | None:
        self._last_failure_gate = None
        self._bars.append(bar)
        if len(self._bars) < self.minimum_history:
            self._last_failure_gate = "ema200"
            return None
        bars = tuple(self._bars)
        index = len(bars) - 1
        started = time.monotonic()
        features = _features(bars, ha_mode=self._ha_mode)
        # Catch the virtual chain up over any history it has not seen (warm-up),
        # then evaluate the current bar.  Only an entry of the chain is a signal.
        while self._chain_next < index:
            self._step_chain(bars, features, self._chain_next)
            self._chain_next += 1
        signal, gate = self._step_chain(bars, features, index)
        self._chain_next = index + 1
        self._last_failure_gate = gate
        latest_atr = features["atr"][index]
        self._latest_atr = Decimal(str(latest_atr)) if latest_atr else None
        self._latest_indicators = {
            name: (str(features[name][index]) if features[name][index] is not None else None)
            for name in ("atr", "ema", "adx", "plus_di", "minus_di", "vwap")
        }
        LOGGER.info(
            "tai signal compute seconds=%.3f bars=%d", time.monotonic() - started, len(bars)
        )
        return signal

    def _step_chain(
        self, bars: tuple[ClosedBar, ...], features: Mapping[str, Any], index: int
    ) -> tuple[TaiSignal | None, str | None]:
        """Advance the virtual chain by one bar; return the entry (if any) and a gate."""
        bar = bars[index]
        exit_index = self._chain_last_exit_index
        refresh_ready = exit_index is not None and index - exit_index >= REFRESH_BARS
        in_trade_at_start = self._chain_trade is not None
        signal, gate = self._evaluate(bars, features, index, refresh_ready)
        entered: TaiSignal | None = None
        if self._chain_trade is None and signal is not None:
            risk = abs(float(signal.entry) - float(signal.stop))
            self._chain_trade = _VirtualTrade(
                signal.direction, float(signal.entry), risk, float(signal.stop)
            )
            entered = signal
        elif signal is not None:
            gate = "chain_in_trade"
        trade = self._chain_trade
        if trade is not None and trade.manage(float(bar.high), float(bar.low)):
            self._chain_trade = None
        if in_trade_at_start and self._chain_trade is None:
            self._chain_last_exit_index = index
        return entered, (None if entered is not None else gate)

    def _evaluate(
        self,
        bars: tuple[ClosedBar, ...],
        features: Mapping[str, Any],
        index: int,
        refresh_ready: bool,
    ) -> tuple[TaiSignal | None, str | None]:
        """Evaluate cross and refresh candidates on one bar (T-162 port order)."""
        if features["ema"][index] is None:
            return None, "ema200"
        if (
            features["adx"][index] is None
            or features["plus_di"][index] is None
            or features["minus_di"][index] is None
        ):
            return None, "adx"
        atr, vwap = features["atr"][index], features["vwap"][index]
        if atr is None or vwap is None or atr <= 0:
            return None, "vwap_distance"
        candidates: list[Direction] = []
        if features["buy"][index]:
            candidates.append(Direction.BUY)
        if features["sell"][index]:
            candidates.append(Direction.SELL)
        if refresh_ready:
            candidates.extend((Direction.BUY, Direction.SELL))
        if not candidates:
            return None, "ha_cross"
        first_gate: str | None = None
        for candidate in candidates:
            signal, gate = self._candidate(bars, features, index, candidate)
            if signal is not None:
                return signal, None
            first_gate = first_gate or gate
        return None, first_gate

    @staticmethod
    def _candidate(
        bars: tuple[ClosedBar, ...],
        features: Mapping[str, Any],
        index: int,
        direction: Direction,
    ) -> tuple[TaiSignal | None, str | None]:
        bar = bars[index]
        ema = Decimal(str(features["ema"][index]))
        adx = float(features["adx"][index])
        plus = float(features["plus_di"][index])
        minus = float(features["minus_di"][index])
        atr = float(features["atr"][index])
        vwap = float(features["vwap"][index])
        buy = direction is Direction.BUY
        if (buy and bar.close <= ema) or (not buy and bar.close >= ema):
            return None, "ema200"
        if adx < 20 or (buy and plus <= minus) or (not buy and minus <= plus):
            return None, "adx"
        vwap_decimal = Decimal(str(vwap))
        if (buy and bar.close <= vwap_decimal) or (not buy and bar.close >= vwap_decimal):
            return None, "vwap_distance"
        if abs(float(bar.close) - vwap) / atr > VWAP_DISTANCE_ATR:
            return None, "vwap_distance"
        if index < SWING_LOOKBACK:
            return None, "swing"
        previous = bars[index - SWING_LOOKBACK : index]
        stop = (
            min(item.low for item in previous) - Decimal(str(atr * 0.20))
            if buy
            else max(item.high for item in previous) + Decimal(str(atr * 0.20))
        )
        risk = bar.close - stop if buy else stop - bar.close
        if risk <= 0 or float(risk) / atr > MAX_RISK_ATR:
            return None, "risk"
        return TaiSignal(direction, bar.close, stop), None


def _raw_rule(raw: Mapping[str, Any], *names: str) -> tuple[Decimal, str]:
    for name in names:
        value = raw.get(name)
        if isinstance(value, Mapping):
            number = value.get("value")
            unit = value.get("unit")
            if number is not None and isinstance(unit, str) and unit.strip():
                return _as_decimal(number, name), unit.strip().upper()
    raise InstrumentDataError(f"broker response is missing {names[0]}")


def parse_tai_instrument_rules(payload: Mapping[str, Any]) -> TaiInstrumentRules:
    """Parse Capital.com market details without inventing broker terms.

    Capital.com does not return ``tickSize`` or ``valuePerPoint`` in every
    ``/markets/{epic}`` response.  The search response supplies the tick and
    ``instrument.lotSize`` is the contract value-per-point fallback for the
    index CFDs used by this experiment.  The API also calls the protective
    distance ``minStopOrProfitDistance`` and commonly expresses it as a
    percentage of the current quote.
    """
    instrument = payload.get("instrument")
    rules = payload.get("dealingRules")
    if not isinstance(instrument, Mapping) or not isinstance(rules, Mapping):
        raise InstrumentDataError("broker market details require instrument and dealingRules")
    snapshot = payload.get("snapshot")
    tick_raw = instrument.get("tickSize")
    if tick_raw is None and isinstance(snapshot, Mapping):
        decimal_places = snapshot.get("decimalPlacesFactor")
        if isinstance(decimal_places, int) and decimal_places >= 0:
            tick_raw = Decimal("1").scaleb(-decimal_places)
    tick = _as_decimal(tick_raw, "tickSize")
    minimum, min_unit = _raw_rule(rules, "minDealSize")
    step, step_unit = _raw_rule(rules, "minSizeIncrement")
    stop, stop_unit = _raw_rule(
        rules,
        "minStopOrLimitDistance",
        "minNormalStopOrLimitDistance",
        "minStopOrProfitDistance",
        "minStopDistance",
        "minDistance",
    )
    try:
        limit, limit_unit = _raw_rule(rules, "minLimitDistance")
    except InstrumentDataError:
        limit, limit_unit = stop, stop_unit
    if min_unit != step_unit:
        raise InstrumentDataError("broker size rule units do not match")
    value_raw = instrument.get("valuePerPoint")
    if value_raw is None:
        value_raw = instrument.get("lotSize")
    value = _as_decimal(value_raw, "valuePerPoint")
    # Capital distance rules are normally POINTS.  Preserve a non-point unit
    # in the metadata and convert only known tick/point and quote-percentage
    # representations into absolute price distances.
    reference = None
    if isinstance(snapshot, Mapping):
        raw_bid = snapshot.get("bid")
        raw_offer = snapshot.get("offer", snapshot.get("ask"))
        if raw_offer is not None:
            reference = _as_decimal(raw_offer, "offer")
        elif raw_bid is not None:
            reference = _as_decimal(raw_bid, "bid")

    def distance(value: Decimal, unit: str, field: str) -> Decimal:
        if unit in {"POINT", "POINTS"}:
            return value * tick
        if unit in {"PERCENT", "PERCENTAGE"}:
            if reference is None:
                raise InstrumentDataError(f"broker {field} percentage needs a quote")
            return reference * value / Decimal("100")
        return value

    stop_distance = distance(stop, stop_unit, "minimum stop distance")
    limit_distance = distance(limit, limit_unit, "minimum limit distance")
    bid = (
        _as_decimal(snapshot["bid"], "bid")
        if isinstance(snapshot, Mapping) and snapshot.get("bid") is not None
        else None
    )
    ask_raw = snapshot.get("offer", snapshot.get("ask")) if isinstance(snapshot, Mapping) else None
    ask = _as_decimal(ask_raw, "offer") if ask_raw is not None else None
    return TaiInstrumentRules(
        min_size=minimum,
        size_step=step,
        value_per_point=value,
        tick_size=tick,
        min_stop_distance=stop_distance,
        min_limit_distance=limit_distance,
        bid=bid,
        ask=ask,
    )


class CapitalInstrumentRulesProvider:
    """Read-only Capital.com rules provider; refreshes once per entry snapshot.

    A TradingView entry needs the same instrument snapshot in the signal builder,
    order factory, and Guardian market context.  Without a request-scoped snapshot,
    each consumer refetches ``/markets`` and ``/markets/{epic}``, adding several
    avoidable network round trips to the entry path.
    """

    def __init__(self, client: Any, epic: str) -> None:
        if not epic.strip():
            raise ValueError("epic must not be empty")
        self._client = client
        self.epic = epic.strip()

        # ContextVar values are copied into the bounded Guardian worker threads by
        # RuntimeContextProvider.  A thread-local cache stopped at the pool
        # boundary, so the market-context read fetched /markets/{epic} again.
        self._snapshot: ContextVar[tuple[str, TaiInstrumentRules] | None] = ContextVar(
            "tai_instrument_rules_snapshot", default=None
        )

    @contextmanager
    def snapshot(self, epic: str | None = None) -> Iterator[TaiInstrumentRules]:
        """Fetch rules once and reuse them for one synchronous entry operation."""
        target = (epic or self.epic).strip()
        rules = self._fetch(target)
        token = self._snapshot.set((target, rules))
        try:
            yield rules
        finally:
            self._snapshot.reset(token)

    def __call__(self, epic: str | None = None) -> TaiInstrumentRules:
        target = (epic or self.epic).strip()
        cached = self._snapshot.get()
        if isinstance(cached, tuple) and len(cached) == 2 and cached[0] == target:
            return cached[1]
        return self._fetch(target)

    def _fetch(self, target: str) -> TaiInstrumentRules:
        details = self._client.market_details(target)
        if not isinstance(details, Mapping):
            raise TaiDemoRefused("broker instrument rules are unavailable")
        # ``tickSize`` is present in the exact market-search result even when
        # the details endpoint omits it.  Enrich a copy so the parser remains
        # pure and we do not substitute a hard-coded instrument default.
        instrument = details.get("instrument")
        if isinstance(instrument, Mapping) and instrument.get("tickSize") is None:
            search = self._client.search_markets(target)
            matches = [
                item for item in search if isinstance(item, Mapping) and item.get("epic") == target
            ]
            if len(matches) == 1 and matches[0].get("tickSize") is not None:
                enriched = dict(details)
                enriched_instrument = dict(instrument)
                enriched_instrument["tickSize"] = matches[0]["tickSize"]
                enriched["instrument"] = enriched_instrument
                details = enriched
        return parse_tai_instrument_rules(details)


class CapitalBalanceProvider:
    """Read the account balance before each potential entry, without persisting PII."""

    def __init__(self, client: Any, account_id: str | None = None) -> None:
        self._client = client
        self._account_id = account_id

    def __call__(self) -> Decimal:
        payload = self._client.account_info()
        accounts = payload.get("accounts") if isinstance(payload, Mapping) else None
        if not isinstance(accounts, Sequence) or isinstance(accounts, str):
            raise TaiDemoRefused("broker account balance is unavailable")
        usable = [item for item in accounts if isinstance(item, Mapping) and item.get("accountId")]
        candidates = (
            [item for item in usable if item.get("accountId") == self._account_id]
            if self._account_id is not None
            else usable
        )
        # ``ACCOUNT_ID`` is the bot's stable internal label (``acct-01``), while
        # Capital.com returns a broker-owned account UUID.  When the two namespaces
        # do not match, retain the safety guard but use the broker's own unambiguous
        # selection rules: one account, or exactly one preferred account.
        if self._account_id is None or not candidates:
            preferred = [item for item in usable if item.get("preferred") is True]
            if len(candidates) == 0 and len(usable) == 1:
                candidates = usable
            elif len(preferred) == 1:
                candidates = preferred
        if len(candidates) != 1:
            raise TaiDemoRefused("broker account balance is ambiguous")
        balance = candidates[0].get("balance")
        if isinstance(balance, Mapping):
            balance = balance.get("balance")
        return _as_decimal(balance, "account balance")


def _round_price(value: Decimal, tick: Decimal, direction: Direction, *, stop: bool) -> Decimal:
    """Round both levels away/toward price using the broker-safe side rule.

    BUY stops and targets both floor to a tick; SELL stops and targets both
    ceil.  The resulting stop remains on the protective side and targets move
    toward the entry rather than widening the requested structure.
    """
    del stop  # The direction determines the safe rounding side for both levels.
    ratio = value / tick
    mode = ROUND_FLOOR if direction is Direction.BUY else ROUND_CEILING
    return ratio.to_integral_value(rounding=mode) * tick


class TaiMarketSource:
    """Live quote and volatility for the Risk Guardian's market snapshot.

    Bid and ask come from the broker market details fetched for this epic, ATR from
    the Tai signal provider's last evaluated bar.  Anything missing raises, so the
    Guardian rejects instead of approving on a guess.
    """

    def __init__(
        self,
        rules_provider: Callable[[str], TaiInstrumentRules],
        signal: Any,
        epic: str,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._rules = rules_provider
        self._signal = signal
        self._epic = epic
        self._clock = clock

    def __call__(self, _instrument: str) -> Any:
        from trader.risk.guardian import MarketSnapshot
        from trader.runtime.context import ContextUnavailable

        rules = self._rules(self._epic)
        atr = getattr(self._signal, "latest_atr", None)
        if rules.bid is None or rules.ask is None or rules.bid <= 0 or rules.ask < rules.bid:
            raise ContextUnavailable("broker quote is unavailable")
        if not isinstance(atr, Decimal) or atr <= 0:
            raise ContextUnavailable("ATR is unavailable")
        return MarketSnapshot(
            latest_data_at=self._clock(),
            market_open=True,
            in_break=False,
            bid=rules.bid,
            ask=rules.ask,
            atr=atr,
        )


class TaiOrderFactory:
    """Create price-level orders with strict tick and minimum-distance checks."""

    allows_price_rounding = True

    def __init__(self, epic: str, rules_provider: Callable[[str], TaiInstrumentRules]) -> None:
        self.epic = epic
        self._rules = rules_provider

    def __call__(self, signal: TaiSignal, cycle_id: str, size: Decimal) -> OrderRequest:
        rules = self._rules(self.epic)
        if (
            rules.tick_size is None
            or rules.min_stop_distance is None
            or rules.min_limit_distance is None
        ):
            raise TaiDemoRefused("broker tick and minimum distance rules are required")
        stop = _round_price(signal.stop, rules.tick_size, signal.direction, stop=True)
        targets = signal.levels()
        target = _round_price(targets[2], rules.tick_size, signal.direction, stop=False)
        stop_distance = abs(signal.entry - stop)
        target_distance = abs(target - signal.entry)
        if stop_distance < rules.min_stop_distance:
            raise TaiDemoRefused("structure stop is closer than the broker minimum stop distance")
        if target_distance < rules.min_limit_distance:
            raise TaiDemoRefused("target is closer than the broker minimum limit distance")
        return OrderRequest(cycle_id, self.epic, signal.direction, size, signal.entry, stop, target)


class TaiDemoRuntimeAdapter:
    """Connect lake-fed closed minutes to the runner and schedule source."""

    def __init__(
        self,
        runner: TaiDemoRunner,
        source: Any,
        builder: ThreeMinuteBarBuilder,
        *,
        journal: Journal | None = None,
        alert: Alert | None = None,
        pending_bars: Mapping[str, ClosedBar] | None = None,
        shadow_book: object | None = None,
        forward_retention: ForwardBarRetentionShadow | None = None,
    ) -> None:
        self.runner = runner
        self.source = source
        self.builder = builder
        self._journal = journal or (lambda _event: None)
        self._alert = alert or (lambda message: LOGGER.info("tai demo: %s", message))
        self._feed_stale = False
        self._bars = dict(pending_bars or {})
        self._shadow_book = shadow_book
        self._forward_retention = forward_retention
        self._last_quiet_cycle_log_at = 0.0
        self._suppressed_quiet_cycle_logs = 0

    @property
    def feed_stale(self) -> bool:
        return self._feed_stale

    def snapshot_state(self) -> dict[str, _ManagedPosition]:
        """Return runner state for an in-process runtime composition retry."""
        return self.runner.snapshot_state()

    def pending_bars(self) -> dict[str, ClosedBar]:
        """Return queued closed bars that have not reached the cycle runtime."""
        return dict(self._bars)

    def health_snapshot(self) -> dict[str, dict[str, object]]:
        """Return the runner's secret-free outcome counters for /health."""
        return self.runner.health_snapshot()

    def mark_feed_stale(self) -> None:
        """Fail closed and emit one bounded stale-feed alert per outage."""
        if self._forward_retention is not None:
            try:
                self._forward_retention.finalize_due()
            except Exception:  # noqa: BLE001 - research observer never affects trading
                LOGGER.warning("T-414 forward retention finalization failed", exc_info=True)
        if self._feed_stale:
            return
        self._feed_stale = True
        self._journal(
            {
                "event": "tai_feed_stale",
                "reason": "no_new_closed_minute_for_5_minutes",
            }
        )
        self._alert("Tai feed stale: no new closed minute for 5 minutes.")

    def mark_feed_healthy(self) -> None:
        """Allow decisions again after the tailer observes a new minute."""
        if not self._feed_stale:
            return
        self._feed_stale = False
        self._journal({"event": "tai_feed_recovered"})

    def on_minute_bar(self, minute: TaiMinuteBar) -> ClosedBar | None:
        forward_retention = self._forward_retention
        if forward_retention is not None:
            try:
                forward_retention.finalize_due(minute.at)
                forward_retention.on_bar(
                    ForwardBar(
                        closed_at=minute.at,
                        open=minute.open,
                        high=minute.high,
                        low=minute.low,
                        close=minute.close,
                    )
                )
            except Exception:  # noqa: BLE001 - research observer never affects trading
                LOGGER.warning("T-414 forward bar observer failed", exc_info=True)
        bar = self.builder.add(minute)
        if bar is None:
            return None
        shadow = self._shadow_book
        if shadow is not None:
            observe_bar = getattr(shadow, "on_bar", None)
            if callable(observe_bar):
                try:
                    observe_bar(bar)
                except Exception:  # noqa: BLE001 - shadow comparison never affects trading
                    LOGGER.warning("T-336 shadow bar observer failed", exc_info=True)
        event_id = f"bar:3M:{bar.epic}:{bar.at.isoformat()}"
        self._bars[event_id] = bar
        from trader.runtime.composition import CycleTrigger

        self.source.emit(CycleTrigger("bar_close", event_id, bar.at))
        return bar

    def run(self, cycle: object) -> DemoOutcome:
        event_id = str(getattr(cycle, "event_id", ""))
        bar = self._bars.pop(event_id, None)
        if bar is None:
            return DemoOutcome("NO_TRADE", "bar_unavailable", event_id)
        signal = getattr(self.runner, "_signal", None)
        warmup_bars = getattr(signal, "warmup_bars", 0)
        LOGGER.info(
            "tai demo heartbeat event=%s at=%s warmup_bars=%s",
            event_id,
            bar.at.isoformat(),
            warmup_bars,
        )
        if self._feed_stale:
            return DemoOutcome("NO_TRADE", "feed_stale", event_id)
        started = time.monotonic()
        outcome = self.runner.on_bar(bar)
        elapsed = time.monotonic() - started
        quiet_cycle = (
            outcome.action == "NO_TRADE" and outcome.reason == "awaiting_tradingview_alert"
        )
        now = time.monotonic()
        if quiet_cycle and now - self._last_quiet_cycle_log_at < 30.0:
            self._suppressed_quiet_cycle_logs += 1
        else:
            suppressed = self._suppressed_quiet_cycle_logs
            self._suppressed_quiet_cycle_logs = 0
            self._last_quiet_cycle_log_at = now
            LOGGER.info(
                "tai demo cycle seconds=%.3f outcome=%s reason=%s%s",
                elapsed,
                outcome.action,
                outcome.reason,
                f" suppressed={suppressed}" if suppressed else "",
            )
        return outcome


class TaiRuntimeGroup:
    """One Tai runtime per instrument behind the single hook the cycle runtime calls."""

    def __init__(self, adapters: Mapping[str, TaiDemoRuntimeAdapter]) -> None:
        if not adapters:
            raise ValueError("at least one Tai runtime is required")
        self.adapters: dict[str, TaiDemoRuntimeAdapter] = dict(adapters)

    @property
    def runner(self) -> TaiDemoRunner:
        """The first instrument's runner (single-instrument callers)."""
        return next(iter(self.adapters.values())).runner

    def runner_for(self, epic: str) -> TaiDemoRunner | None:
        adapter = self.adapters.get(epic)
        return adapter.runner if adapter is not None else None

    def run(self, cycle: object) -> DemoOutcome:
        event_id = str(getattr(cycle, "event_id", ""))
        parts = event_id.split(":", 3)
        adapter = self.adapters.get(parts[2]) if len(parts) == 4 else None
        if adapter is None:
            return DemoOutcome("NO_TRADE", "bar_unavailable", event_id)
        return adapter.run(cycle)

    def health_snapshot(self) -> dict[str, Any]:
        merged: dict[str, Any] = {}
        for adapter in self.adapters.values():
            merged.update(adapter.health_snapshot())
        return merged

    def snapshot_state(self) -> dict[str, _ManagedPosition]:
        merged: dict[str, _ManagedPosition] = {}
        for adapter in self.adapters.values():
            merged.update(adapter.snapshot_state())
        return merged

    def pending_bars(self) -> dict[str, ClosedBar]:
        merged: dict[str, ClosedBar] = {}
        for adapter in self.adapters.values():
            merged.update(adapter.pending_bars())
        return merged


def build_tai_demo_runtime(
    settings: object,
    *,
    epic: str,
    order_manager: OrderManager,
    position_gateway: PositionGateway,
    control: Control,
    source: Any,
    builder: ThreeMinuteBarBuilder,
    balance_provider: Callable[[], Decimal],
    rules_provider: Callable[[str], TaiInstrumentRules],
    signal_provider: Callable[[ClosedBar], TaiSignal | None] | None = None,
    journal: Callable[[Mapping[str, object]], None] | None = None,
    alert: Callable[[str], None] | None = None,
    managed_state: Mapping[str, _ManagedPosition] | None = None,
    pending_bars: Mapping[str, ClosedBar] | None = None,
    state_path: Path | None = None,
    market_open: Callable[[datetime], bool] | None = None,
    start_balance_store: StartBalanceStore | None = None,
    activity_provider: Callable[[datetime, datetime], Sequence[Mapping[str, object]]] | None = None,
    shadow_book: object | None = None,
    forward_retention: ForwardBarRetentionShadow | None = None,
) -> TaiDemoRuntimeAdapter | None:
    """Compose the guarded T-186 runtime only when the explicit experiment is on."""
    demo_settings = TaiDemoSettings.from_settings(settings)
    if not demo_settings.enabled:
        return None
    signal = signal_provider or TaiSignalProvider()
    if isinstance(signal, TaiSignalProvider) and journal is not None:
        journal(
            {
                "event": "tai_demo_warmup",
                "epic": epic,
                "bars": signal.warmup_bars,
                "required": signal.minimum_history,
                "ready": signal.warmup_ready,
                "ha_mode": signal.ha_mode,
            }
        )

    def runtime_journal(payload: Mapping[str, object]) -> None:
        if journal is not None:
            journal(payload)
        if forward_retention is not None:
            try:
                forward_retention.on_event(payload)
            except Exception:  # noqa: BLE001 - research observer never affects trading
                LOGGER.warning("T-414 forward alert observer failed", exc_info=True)

    effective_journal = (
        runtime_journal if journal is not None or forward_retention is not None else None
    )
    runner = TaiDemoRunner(
        settings=demo_settings,
        order_manager=order_manager,
        position_gateway=position_gateway,
        signal_provider=signal,
        order_factory=TaiOrderFactory(epic, rules_provider),
        control=control,
        balance_provider=balance_provider,
        instrument_rules_provider=rules_provider,
        dry_run=demo_settings.dry_run,
        journal=effective_journal,
        alert=alert,
        managed_state=managed_state,
        state_path=state_path,
        epic=epic,
        market_open=market_open,
        start_balance_store=start_balance_store,
        activity_provider=activity_provider,
        signal_observer=(
            getattr(shadow_book, "on_signal", None) if shadow_book is not None else None
        ),
    )
    return TaiDemoRuntimeAdapter(
        runner,
        source,
        builder,
        journal=effective_journal,
        alert=alert,
        pending_bars=pending_bars,
        shadow_book=shadow_book,
        forward_retention=forward_retention,
    )


__all__ = [
    "TaiRuntimeGroup",
    "epic_aliases",
    "CapitalBalanceProvider",
    "CapitalInstrumentRulesProvider",
    "build_tai_demo_runtime",
    "TaiDemoRuntimeAdapter",
    "TaiMinuteBar",
    "TaiOrderFactory",
    "TaiSignalProvider",
    "ThreeMinuteBarBuilder",
    "REFRESH_BARS",
    "HA_MODES",
    "minute_bar_from_candle",
    "parse_tai_instrument_rules",
]
