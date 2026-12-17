"""Offline shadow-book matching for T-336.

This module is deliberately data-only: it accepts already-recorded shadow and
TradingView trade records and never receives a broker gateway or order manager.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Literal

MatchKind = Literal["matched", "alert_only", "shadow_only"]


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


@dataclass(frozen=True, slots=True)
class TradeMatch:
    kind: MatchKind
    shadow_id: str | None
    alert_id: str | None
    entry_difference: Decimal | None = None
    stop_difference: Decimal | None = None
    cause: str | None = None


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
    alert_rows = list(alerts)
    unused = set(range(len(shadow_rows)))
    matches: list[TradeMatch] = []
    for alert in sorted(alert_rows, key=lambda row: row.opened_at):
        candidates = [
            index
            for index in unused
            if shadow_rows[index].epic == alert.epic
            and shadow_rows[index].direction == alert.direction
            and abs(shadow_rows[index].opened_at - alert.opened_at) <= bar_window
        ]
        if not candidates:
            matches.append(
                TradeMatch("alert_only", None, alert.trade_id, cause="no_shadow_within_bar")
            )
            continue
        index = min(candidates, key=lambda item: abs(shadow_rows[item].opened_at - alert.opened_at))
        unused.remove(index)
        shadow = shadow_rows[index]
        matches.append(
            TradeMatch(
                "matched",
                shadow.trade_id,
                alert.trade_id,
                entry_difference=alert.entry - shadow.entry,
                stop_difference=alert.stop - shadow.stop,
            )
        )
    matches.extend(
        TradeMatch("shadow_only", shadow_rows[index].trade_id, None, cause="no_alert_within_bar")
        for index in sorted(unused, key=lambda item: shadow_rows[item].opened_at)
    )
    return tuple(matches)


def classify_cause(*, entry_difference: Decimal | None, stop_difference: Decimal | None) -> str:
    """Return a fixed, non-LLM cause label for a simple unmatched diff."""

    if entry_difference is None:
        return "other"
    if stop_difference is not None and stop_difference != 0:
        return "structure_stop"
    if entry_difference != 0:
        return "spread_or_slippage"
    return "other"


def daily_card(matches: Iterable[TradeMatch]) -> dict[str, int | float]:
    rows = list(matches)
    matched = sum(row.kind == "matched" for row in rows)
    alerts = sum(row.kind == "alert_only" for row in rows)
    shadows = sum(row.kind == "shadow_only" for row in rows)
    total = matched + alerts
    return {
        "matched": matched,
        "alert_only": alerts,
        "shadow_only": shadows,
        "match_rate": (matched / total if total else 0.0),
    }


def write_daily_card(path: str | Path, matches: Iterable[TradeMatch]) -> dict[str, int | float]:
    """Write a stable Markdown card; no model-generated numbers are involved."""

    card = daily_card(matches)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        "# T-336 shadow-vs-TradingView daily card\n\n"
        f"- Matched: {card['matched']}\n"
        f"- Alert-only: {card['alert_only']}\n"
        f"- Shadow-only: {card['shadow_only']}\n"
        f"- Match rate: {card['match_rate']:.1%}\n",
        encoding="utf-8",
    )
    return card
