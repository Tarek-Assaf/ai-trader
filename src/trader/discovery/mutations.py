"""Deterministic modifications of a strategy the agent already tested.

These need no language model, so the agent keeps studying and refining when the model budget is
spent.  Each modification is a valid ``StrategySpec`` and is counted as a trial by the lab.
"""

from __future__ import annotations

from typing import Literal

from trader.lab.spec import ExitRule, StopExit, StrategySpec, TargetExit

SESSIONS: tuple[Literal["asia", "london", "new_york"], ...] = ("asia", "london", "new_york")
REGIMES: tuple[Literal["trending_up", "trending_down", "ranging", "high_volatility"], ...] = (
    "trending_up",
    "trending_down",
    "ranging",
    "high_volatility",
)
TIMEFRAMES: tuple[Literal[1, 3, 5, 15, 60], ...] = (1, 3, 5, 15, 60)


def _scaled(rule: ExitRule, factor: float) -> ExitRule:
    if isinstance(rule, StopExit | TargetExit):
        return rule.model_copy(update={"distance": round(rule.distance * factor, 6)})
    return rule


def mutations(spec: StrategySpec, *, limit: int = 8) -> list[StrategySpec]:
    """Wider and tighter exits, a session or regime filter, and a neighbouring timeframe."""
    found: list[StrategySpec] = []

    for factor in (0.75, 1.5):
        found.append(
            spec.model_copy(
                update={"exit_rules": tuple(_scaled(rule, factor) for rule in spec.exit_rules)}
            )
        )
    if any(isinstance(rule, TargetExit) for rule in spec.exit_rules):
        found.append(
            spec.model_copy(
                update={
                    "exit_rules": tuple(
                        _scaled(rule, 1.5) if isinstance(rule, TargetExit) else rule
                        for rule in spec.exit_rules
                    )
                }
            )
        )
    if not spec.session_filters:
        found.extend(spec.model_copy(update={"session_filters": (name,)}) for name in SESSIONS)
    if not spec.regime_filters:
        found.extend(spec.model_copy(update={"regime_filters": (name,)}) for name in REGIMES[:2])
    index = TIMEFRAMES.index(spec.timeframe_minutes)
    for neighbour in (index - 1, index + 1):
        if 0 <= neighbour < len(TIMEFRAMES):
            found.append(spec.model_copy(update={"timeframe_minutes": TIMEFRAMES[neighbour]}))
    unique: list[StrategySpec] = []
    seen: set[str] = set()
    for item in found:
        key = item.model_dump_json()
        if key not in seen and item != spec:
            seen.add(key)
            unique.append(item)
    return unique[:limit]
