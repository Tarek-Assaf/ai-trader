"""Model-free strategy mining: a genetic search over the strategy grammar, scored on the data.

No language model and no pre-found strategy is needed.  The miner builds random but valid
strategies out of the lab's own building blocks, scores each on one part of the lab's in-sample
history, checks it on a later in-sample part, breeds the best, and returns the survivors.  They are
only *candidates*: the Strategy Lab's out-of-sample, cost-stress and sealed-holdout gates still
decide.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from trader.discovery.mutations import merge_specs, mutations
from trader.lab.spec import StrategySpec, StrategySpecError, parse_strategy_spec

Screen = Callable[[StrategySpec], dict[str, Any]]


@dataclass(frozen=True)
class MinerConfig:
    population: int = 24
    generations: int = 6
    keep: int = 8
    min_fit_trades: int = 40
    min_check_trades: int = 25
    results: int = 6
    max_seconds: float = 900.0
    timeframes: tuple[int, ...] = (5, 5, 3, 1)  # repeated values weight the faster bars


def _vs(
    indicator: str, period: int | None, operator: str, other: str, other_period: int | None
) -> dict[str, Any]:
    cond: dict[str, Any] = {
        "indicator": indicator,
        "operator": operator,
        "threshold": 0.0,
        "threshold_indicator": other,
    }
    if period is not None:
        cond["period"] = period
    if other_period is not None:
        cond["threshold_period"] = other_period
    return cond


def _templates(rng: random.Random, direction: str) -> list[dict[str, Any]]:
    """Plausible building blocks, oriented for the direction, with randomised settings."""
    up = direction == "long"
    fast, slow = rng.choice([(9, 21), (20, 50), (50, 200), (12, 26)])
    window = rng.choice([10, 20, 30, 55])
    rsi_period = rng.choice([7, 14, 21])
    cut = rng.choice([20, 25, 30, 35])
    adx_floor = float(rng.choice([18, 22, 26, 30]))
    return [
        _vs("ema", fast, "gt" if up else "lt", "ema", slow),  # trend alignment
        _vs("close", None, "gt" if up else "lt", "rolling_high" if up else "rolling_low", window)
        | {"threshold_lookback": 1},  # breakout of the prior channel
        _vs("close", None, "lt" if up else "gt", "rolling_low" if up else "rolling_high", window)
        | {"threshold_lookback": 1},  # fade the channel edge
        {
            "indicator": "rsi",
            "period": rsi_period,
            "operator": "lt" if up else "gt",
            "threshold": float(cut if up else 100 - cut),
        },  # mean-reversion stretch
        {
            "indicator": "rsi",
            "period": rsi_period,
            "operator": "gt" if up else "lt",
            "threshold": float(50 + (50 - cut) / 2 if up else 50 - (50 - cut) / 2),
        },  # momentum
        _vs("close", None, "gt" if up else "lt", "prior_day_high" if up else "prior_day_low", None),
        _vs("close", None, "gt" if up else "lt", "session_vwap", None),
        _vs(
            "close",
            None,
            "gt" if up else "lt",
            "opening_range_high" if up else "opening_range_low",
            None,
        ),
        {"indicator": "adx", "period": 14, "operator": "gt", "threshold": adx_floor},
        _vs(
            "close",
            None,
            "lt" if up else "gt",
            "bollinger_lower" if up else "bollinger_upper",
            None,
        )
        | {"threshold_period": 20},
    ]


def random_spec(
    rng: random.Random, instruments: Sequence[str], timeframes: Sequence[int]
) -> StrategySpec | None:
    direction = rng.choice(["long", "short"])
    pool = _templates(rng, direction)
    conditions = rng.sample(pool, k=rng.choice([1, 2, 2, 3]))
    exits: list[dict[str, Any]] = [
        {"kind": "stop", "distance": rng.choice([0.8, 1.0, 1.5, 2.0, 2.5]), "unit": "atr"},
        {"kind": "target", "distance": rng.choice([1.0, 1.5, 2.0, 3.0, 4.0]), "unit": "atr"},
    ]
    if rng.random() < 0.3:
        exits.append({"kind": "time_stop", "bars": rng.choice([12, 24, 48, 96])})
    payload: dict[str, Any] = {
        "schema_version": 1,
        "instrument": rng.choice(list(instruments)),
        "direction": direction,
        "timeframe_minutes": rng.choice(list(timeframes)),
        "entry_conditions": conditions,
        "exit_rules": exits,
    }
    if rng.random() < 0.4:
        payload["session_filters"] = [rng.choice(["asia", "london", "new_york"])]
    if rng.random() < 0.25:
        payload["regime_filters"] = [
            rng.choice(["trending_up", "trending_down", "ranging", "high_volatility"])
        ]
    try:
        return parse_strategy_spec(payload)
    except (StrategySpecError, ValueError):
        return None


def fitness(row: dict[str, Any], config: MinerConfig) -> float:
    """A strategy is only as good as its weaker half, and needs enough trades in both."""
    fit, check = row.get("fit") or {}, row.get("check") or {}
    if int(fit.get("trades") or 0) < config.min_fit_trades:
        return 0.0
    if int(check.get("trades") or 0) < config.min_check_trades:
        return 0.0
    return float(min(fit.get("pf") or 0.0, check.get("pf") or 0.0))


class Miner:
    def __init__(
        self,
        screen: Screen,
        *,
        instruments: Sequence[str],
        config: MinerConfig | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._screen = screen
        self._instruments = tuple(instruments)
        self._config = config or MinerConfig()
        self._clock = clock

    def run(
        self, rng: random.Random, skip: Callable[[StrategySpec], bool] = lambda _s: False
    ) -> list[tuple[StrategySpec, float]]:
        """Return the best strategies found as (spec, fitness), best first."""
        config = self._config
        deadline = self._clock() + config.max_seconds
        scored: dict[str, tuple[StrategySpec, float]] = {}

        def evaluate(spec: StrategySpec | None) -> None:
            if spec is None or self._clock() > deadline:
                return
            key = spec.model_dump_json()
            if key in scored or skip(spec):
                return
            try:
                row = self._screen(spec)
            except Exception:  # noqa: BLE001 - one unusable strategy must not end the search
                scored[key] = (spec, 0.0)
                return
            scored[key] = (spec, fitness(row, config))

        for _ in range(config.population * 3):
            if len(scored) >= config.population:
                break
            evaluate(random_spec(rng, self._instruments, config.timeframes))
        for _generation in range(config.generations):
            ranked = sorted(scored.values(), key=lambda item: item[1], reverse=True)
            parents = [spec for spec, score in ranked[: config.keep] if score > 0.0] or [
                spec for spec, _ in ranked[: config.keep]
            ]
            if not parents or self._clock() > deadline:
                break
            for parent in parents:
                for child in rng.sample(
                    mutations(parent, limit=8), k=min(2, len(mutations(parent, limit=8)))
                ):
                    evaluate(child)
            for _ in range(config.keep):
                first, second = rng.choice(parents), rng.choice(parents)
                evaluate(merge_specs(first, second))
            for _ in range(config.keep // 2):
                evaluate(random_spec(rng, self._instruments, config.timeframes))
        ranked = sorted(scored.values(), key=lambda item: item[1], reverse=True)
        return [(spec, score) for spec, score in ranked if score > 1.0][: config.results]
