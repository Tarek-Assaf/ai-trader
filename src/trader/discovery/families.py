"""Which kinds of idea have been tried, so the agent can see what it has not.

The family is read from the strategy's own indicators, never from its (often long) name.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

# First match wins, so the more specific families come first.
_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("opening range", ("opening_range_high", "opening_range_low")),
    ("prior day levels", ("prior_day_high", "prior_day_low")),
    ("asia range", ("asia_range_high", "asia_range_low")),
    ("session vwap", ("session_vwap",)),
    ("bollinger bands", ("bollinger_upper", "bollinger_lower")),
    ("breakout channel", ("rolling_high", "rolling_low")),
    (
        "candle pattern",
        ("hammer_shape", "inverted_shape", "bull_engulfing", "bear_engulfing", "doji"),
    ),
    ("range compression", ("flat_range_width_atr", "pre_trend_atr")),
    ("time of day", ("utc_minute", "ny_minute")),
    ("oscillator", ("rsi",)),
    ("trend strength", ("adx",)),
    ("moving average", ("ema",)),
)

ALL_FAMILIES: tuple[str, ...] = tuple(name for name, _ in _FAMILIES) + ("other",)


def family_of(spec: Mapping[str, Any]) -> str:
    used: set[str] = set()
    for condition in spec.get("entry_conditions") or ():
        if isinstance(condition, Mapping):
            for key in ("indicator", "threshold_indicator"):
                if condition.get(key):
                    used.add(str(condition[key]))
    for name, indicators in _FAMILIES:
        if used.intersection(indicators):
            return name
    return "other"


def coverage(tested: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Per family: strategies tried, best profit factor and most trades seen."""
    table: dict[str, dict[str, Any]] = {
        name: {"family": name, "tested": 0, "best_oos_pf": None, "most_trades": 0}
        for name in ALL_FAMILIES
    }
    for entry in tested.values():
        if not isinstance(entry, Mapping) or not isinstance(entry.get("spec"), Mapping):
            continue
        row = table[family_of(entry["spec"])]
        row["tested"] += 1
        pf = entry.get("oos_pf")
        if isinstance(pf, int | float) and (row["best_oos_pf"] is None or pf > row["best_oos_pf"]):
            row["best_oos_pf"] = round(float(pf), 3)
        row["most_trades"] = max(int(row["most_trades"]), int(entry.get("trades") or 0))
    return sorted(table.values(), key=lambda row: row["tested"])


def underexplored(tested: Mapping[str, Any], count: int = 4) -> list[str]:
    """The families with the fewest tests, fewest first."""
    return [row["family"] for row in coverage(tested) if row["family"] != "other"][:count]
