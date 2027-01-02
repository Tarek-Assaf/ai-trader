"""Forward-only retention of one-minute bars after a natural alert.

This is a research-side, in-memory primitive. It deliberately rejects backfill or
synthetic observations and has no broker/control dependencies.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

_HORIZON = timedelta(seconds=60)
_STATES = frozenset({"blocked", "executed"})


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


@dataclass(frozen=True)
class ForwardBar:
    """One observed, closed one-minute bar."""

    closed_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal

    def as_dict(self) -> dict[str, str]:
        return {
            "closed_at": _utc(self.closed_at).isoformat(),
            "open": str(self.open),
            "high": str(self.high),
            "low": str(self.low),
            "close": str(self.close),
        }


@dataclass
class _Window:
    alert_id: str
    account_id: str
    instrument: str
    signal_at: datetime
    state: str
    bars: dict[datetime, ForwardBar] = field(default_factory=dict)
    finalized_at: datetime | None = None


class ForwardBarRetention:
    """Keep observed bars in the forward 60-second window for one alert."""

    def __init__(self, *, horizon: timedelta = _HORIZON) -> None:
        if horizon <= timedelta(0):
            raise ValueError("horizon must be positive")
        self._horizon = horizon
        self._windows: dict[str, _Window] = {}

    @property
    def horizon(self) -> timedelta:
        return self._horizon

    def signal_at(self, alert_id: str) -> datetime:
        window = self._windows.get(alert_id)
        if window is None:
            raise KeyError(alert_id)
        return window.signal_at

    def start(
        self,
        *,
        alert_id: str,
        account_id: str,
        instrument: str,
        signal_at: datetime,
        state: str,
    ) -> None:
        if not alert_id or not account_id or not instrument:
            raise ValueError("alert_id, account_id and instrument are required")
        if state not in _STATES:
            raise ValueError("state must be 'blocked' or 'executed'")
        if alert_id in self._windows:
            raise ValueError(f"window already exists for {alert_id}")
        self._windows[alert_id] = _Window(
            alert_id=alert_id,
            account_id=account_id,
            instrument=instrument,
            signal_at=_utc(signal_at),
            state=state,
        )

    def append(self, alert_id: str, bar: ForwardBar, *, source: str = "forward") -> bool:
        """Append one observed bar; return False for an idempotent duplicate."""
        window = self._windows.get(alert_id)
        if window is None:
            raise KeyError(alert_id)
        if source != "forward":
            raise ValueError("only forward observations are accepted")
        if window.finalized_at is not None:
            raise ValueError("window is finalized")
        timestamp = _utc(bar.closed_at)
        if timestamp <= window.signal_at:
            raise ValueError("bar must be after the signal")
        if timestamp > window.signal_at + self._horizon:
            raise ValueError("bar is outside the forward horizon")
        if timestamp in window.bars:
            return False
        if window.bars and timestamp < max(window.bars):
            raise ValueError("bars must be appended in timestamp order")
        window.bars[timestamp] = ForwardBar(
            closed_at=timestamp,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
        )
        return True

    def finalize(self, alert_id: str, observed_until: datetime) -> dict[str, Any]:
        window = self._windows.get(alert_id)
        if window is None:
            raise KeyError(alert_id)
        until = _utc(observed_until)
        if until < window.signal_at:
            raise ValueError("observed_until must not precede the signal")
        window.finalized_at = min(until, window.signal_at + self._horizon)
        bars = [window.bars[key] for key in sorted(window.bars)]
        gaps: list[int] = []
        for earlier, later in zip(bars, bars[1:], strict=False):
            delta = int((_utc(later.closed_at) - _utc(earlier.closed_at)).total_seconds())
            if delta > 60:
                gaps.append(delta - 60)
        missing_reason = None
        if not bars:
            missing_reason = "no_forward_bars_observed"
        elif gaps:
            missing_reason = "forward_bar_gap"
        return {
            "alert_id": window.alert_id,
            "account_id": window.account_id,
            "instrument": window.instrument,
            "signal_at": window.signal_at.isoformat(),
            "state": window.state,
            "horizon_seconds": int(self._horizon.total_seconds()),
            "observed_until": window.finalized_at.isoformat(),
            "bar_count": len(bars),
            "bars": [bar.as_dict() for bar in bars],
            "missing_data": bool(missing_reason),
            "missing_reason": missing_reason,
            "missing_gap_seconds": gaps,
        }


class ForwardBarRetentionShadow:
    """Exception-safe journal/bar adapter for natural-alert retention.

    This is deliberately a side channel: it observes the runner journal and the
    already-closed minute stream, but never participates in order decisions.  A
    window is opened for every blocked or accepted external alert and finalized
    after the next 60 seconds of forward bars (or with an explicit missing
    reason when no bars arrive).
    """

    def __init__(
        self,
        *,
        account_id: str,
        emit: Callable[[Mapping[str, object]], object] | None = None,
        horizon: timedelta = _HORIZON,
    ) -> None:
        if not account_id:
            raise ValueError("account_id is required")
        self._account_id = account_id
        self._emit = emit
        self._retention = ForwardBarRetention(horizon=horizon)
        self._deadlines: dict[str, datetime] = {}
        self._finalized: set[str] = set()

    @staticmethod
    def _signal_time(payload: Mapping[str, object], now: datetime) -> datetime:
        context = payload.get("market_context")
        if isinstance(context, Mapping):
            session = context.get("session")
            if isinstance(session, Mapping):
                value = session.get("alert_received_at")
                if value:
                    try:
                        return _utc(datetime.fromisoformat(str(value).replace("Z", "+00:00")))
                    except ValueError:
                        pass
        return now

    def _record(self, result: Mapping[str, object]) -> None:
        if callable(self._emit):
            try:
                self._emit({"event": "forward_bar_retention", **dict(result)})
            except Exception:  # noqa: BLE001 - research diagnostics never affect trading
                return

    def on_event(self, payload: Mapping[str, object]) -> None:
        """Observe a runner journal event without raising into the hot path."""
        event = str(payload.get("event", ""))
        if event not in {"external_signal", "external_signal_blocked"}:
            return
        alert_id = str(payload.get("cycle_id", ""))
        instrument = str(payload.get("epic", ""))
        if not alert_id or not instrument or alert_id in self._deadlines:
            return
        now = datetime.now(UTC)
        signal_at = self._signal_time(payload, now)
        state = "executed" if event == "external_signal" else "blocked"
        try:
            self._retention.start(
                alert_id=alert_id,
                account_id=self._account_id,
                instrument=instrument,
                signal_at=signal_at,
                state=state,
            )
        except (ValueError, KeyError):
            return
        self._deadlines[alert_id] = signal_at + self._retention.horizon

    def on_bar(self, bar: ForwardBar) -> None:
        """Append a closed bar and finalize windows whose horizon has elapsed."""
        timestamp = _utc(bar.closed_at)
        for alert_id, deadline in tuple(self._deadlines.items()):
            if alert_id in self._finalized:
                continue
            try:
                if timestamp <= deadline:
                    if timestamp > self._retention.signal_at(alert_id):
                        self._retention.append(alert_id, bar)
                else:
                    result = self._retention.finalize(alert_id, timestamp)
                    self._finalized.add(alert_id)
                    self._record(result)
            except (KeyError, ValueError):
                self._finalized.add(alert_id)

    def finalize_due(self, now: datetime | None = None) -> None:
        """Finalize due windows when no new bar arrives (used by bounded polling)."""
        observed = _utc(now or datetime.now(UTC))
        for alert_id, deadline in tuple(self._deadlines.items()):
            if alert_id in self._finalized or observed < deadline:
                continue
            try:
                result = self._retention.finalize(alert_id, observed)
                self._finalized.add(alert_id)
                self._record(result)
            except (KeyError, ValueError):
                self._finalized.add(alert_id)
