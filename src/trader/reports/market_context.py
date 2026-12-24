"""Safe, additive market-context retention for the random-entry study.

This module deliberately produces observational JSON only.  The returned object is
never suitable as an order, sizing, Guardian, or gate input.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal

_SECTION_FIELDS: dict[str, frozenset[str]] = {
    "volume": frozenset(
        {
            "volume",
            "relative_volume",
            "lookback_period",
            "baseline_kind",
            "sample_count",
            "bar_open_time",
            "bar_closed",
            "is_partial",
            "provider",
            "source",
            "captured_at",
            "missing_reason",
        }
    ),
    "spread_slippage": frozenset(
        {
            "bid",
            "ask",
            "mid",
            "spread_points",
            "point_value",
            "quote_timestamp",
            "reference_price",
            "accepted_entry",
            "signed_slippage_points",
            "quote_source",
            "price_precision",
            "tick_size",
            "quote_stale",
            "missing_reason",
        }
    ),
    "session": frozenset(
        {
            "timezone",
            "session_label",
            "market_open",
            "expected_open",
            "in_break",
            "holiday",
            "minutes_from_session_open",
            "epic",
            "calendar_source",
            "calendar_version",
            "bar_open_time",
            "alert_received_at",
            "market_status_source",
            "missing_reason",
        }
    ),
    "news": frozenset(
        {
            "provider",
            "event_id",
            "event_time",
            "currency_or_asset",
            "impact",
            "seconds_to_event",
            "seconds_since_event",
            "is_high_impact_window",
            "retrieved_at",
            "provider_status",
            "missing_reason",
        }
    ),
    "indicator_state": frozenset(
        {
            "htf_snapshot",
            "signal_bar",
            "indicators",
            "missing_reason",
        }
    ),
    "exit_cost_model": frozenset(
        {
            "direction",
            "epic",
            "size",
            "point_value",
            "precision",
            "entry_rule",
            "stop",
            "tp1",
            "tp2",
            "tp3",
            "leg_sizes",
            "break_even_rule",
            "stop_clamp_rule",
            "bar_order_rule",
            "bid_ask_side_rule",
            "tick_size",
            "rounding_rule",
            "minimum_stop_distance",
            "commission",
            "financing",
            "missing_reason",
        }
    ),
}


def _safe(value: object, *, depth: int = 0) -> object:
    """Convert benign scalar/container values to bounded JSON-safe values."""

    if depth > 4:
        return None
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _safe(item, depth=depth + 1) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item, depth=depth + 1) for item in value]
    return str(value)


def _section(raw: Mapping[str, object], name: str) -> dict[str, object]:
    value = raw.get(name)
    if not isinstance(value, Mapping):
        return {"value": None, "missing_reason": f"{name}_not_provided"}
    allowed = _SECTION_FIELDS[name]
    retained = {key: _safe(value[key]) for key in allowed if key in value}
    values = [item for key, item in retained.items() if key != "missing_reason"]
    if not values or all(item is None for item in values):
        retained["value"] = None
        retained.setdefault("missing_reason", f"{name}_not_provided")
    return retained


def build_market_context(
    raw: Mapping[str, object] | None = None,
    *,
    captured_at: str | None = None,
    source: str = "unavailable",
    timeframe: str | None = None,
    alert_id: str | None = None,
    direction: str | None = None,
    htf_snapshot: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build the T-396 context without inventing unavailable market facts.

    Only an explicit ``market_context`` mapping is accepted.  News and other
    sections are allow-listed, so credentials or a full provider payload cannot
    accidentally enter the retained journal.
    """

    source_map = raw if isinstance(raw, Mapping) else {}
    result: dict[str, object] = {
        "captured_at": captured_at or datetime.now(UTC).isoformat(),
        "source": str(source_map.get("source") or source),
        "timeframe": timeframe or (
            str(source_map.get("timeframe")) if source_map.get("timeframe") is not None else None
        ),
        "missing_fields": [],
    }
    if alert_id:
        result["alert_id"] = alert_id
    if direction:
        result["direction"] = direction
    for name in _SECTION_FIELDS:
        section_raw = dict(source_map)
        if name == "indicator_state" and htf_snapshot is not None:
            section_value = _section(source_map, name)
            section_value["htf_snapshot"] = _safe(htf_snapshot)
            section_value.pop("value", None)
            section_value.pop("missing_reason", None)
        else:
            section_value = _section(source_map, name)
        result[name] = section_value
        if section_value.get("value") is None or section_value.get("missing_reason"):
            result["missing_fields"].append(name)
    return result


__all__ = ["build_market_context"]
