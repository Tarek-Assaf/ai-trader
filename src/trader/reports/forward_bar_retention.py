"""Forward-only retention of one-minute bars after a natural alert.

This is a research-side, in-memory primitive. It deliberately rejects backfill or
synthetic observations and has no broker/control dependencies.
"""

from __future__ import annotations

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
