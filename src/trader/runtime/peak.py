"""Equity peak that deposits and withdrawals do not distort (T-291).

The journal stores a *mark*: the equity at the last new high and when it was seen.
The peak to compare against is that mark plus the net non-trading cash flow dated
after it.  The flows are re-read each time and never folded into a fresh mark, so
a late posting still counts, nothing counts twice, and a deposit that shows in
equity before it shows in history is already inside the new high.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

# A flow older than this is assumed to be posted, so it is folded into the mark.
# This also keeps the history read short after the first catch-up.
SETTLE = timedelta(days=1)

CashFlowProvider = Callable[[datetime, datetime], Decimal]


class CashFlowUnavailable(RuntimeError):
    """The peak cannot be adjusted because a trusted input is unreadable."""


@dataclass(frozen=True, slots=True)
class Peak:
    value: Decimal  # compare current equity with this
    mark: Decimal  # persist this as ``peak_equity``
    marked_at: datetime  # persist this as ``peak_at``


def _stored_mark(snapshot: Mapping[str, object]) -> Decimal | None:
    try:
        value = Decimal(str(snapshot["peak_equity"]))
    except (KeyError, ArithmeticError, TypeError, ValueError):
        return None
    return value if value.is_finite() and value > 0 else None


def _stored_time(raw: object, now: datetime) -> datetime:
    try:
        value = raw if isinstance(raw, datetime) else datetime.fromisoformat(str(raw))
    except ValueError:
        raise CashFlowUnavailable("peak_at timestamp is unavailable") from None
    if value.tzinfo is None or value > now:
        raise CashFlowUnavailable("peak_at timestamp is unavailable")
    return value.astimezone(UTC)


def _flow(provider: CashFlowProvider, start: datetime, end: datetime) -> Decimal:
    try:
        value = Decimal(str(provider(start, end)))
    except (ArithmeticError, RuntimeError, TypeError, ValueError):
        raise CashFlowUnavailable("account cash flow is unavailable") from None
    if not value.is_finite():
        raise CashFlowUnavailable("account cash flow is unavailable")
    return value


def resolve_peak(
    snapshot: object,
    equity: Decimal,
    now: datetime,
    cash_flow: CashFlowProvider | None,
) -> Peak:
    """Return the adjusted peak and the mark to store for the current equity."""
    stored = snapshot if isinstance(snapshot, Mapping) else {}
    mark = _stored_mark(stored)
    if mark is None:
        return Peak(equity, equity, now)
    if cash_flow is None or stored.get("peak_at") is None:
        # No broker history, or a snapshot from before marks were dated.
        value = max(mark, equity)
        return Peak(value, value, now)
    marked_at = _stored_time(stored["peak_at"], now)
    settled = now - SETTLE
    if marked_at < settled:
        mark += _flow(cash_flow, marked_at, settled)
        marked_at = settled
        if mark <= 0:
            return Peak(equity, equity, now)
    value = mark + _flow(cash_flow, marked_at, now)
    if equity > value:
        return Peak(equity, equity, now)
    return Peak(value, mark, marked_at)
