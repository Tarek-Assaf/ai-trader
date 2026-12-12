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
    # 1-minute screens took 520-595 s each on the VM, using the whole time budget on 3 to 6
    # strategies; the lab itself still tests 1-minute ideas.
    timeframes: tuple[int, ...] = (5, 5, 5, 3)  # repeated values weight the faster bars


@dataclass(frozen=True)
class MinedCandidate:
    """A screened strategy plus provenance for the discovery report."""

    spec: StrategySpec
    score: float
    origin: str
    event_name: str | None = None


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


def _study_spec(row: dict[str, Any]) -> StrategySpec | None:
    """Build the conservative 5-minute study candidate for one surviving event.

    The market study is descriptive, so this deliberately maps only directional
    survivors to a simple, auditable session-VWAP condition.  Noise and
    ``not_measured`` rows never reach this function.
    """
    direction = int(row.get("direction") or 0)
    if direction not in {-1, 1} or row.get("verdict") != "survives":
        return None
    payload: dict[str, Any] = {
        "schema_version": 1,
        "instrument": str(row.get("instrument") or ""),
        "direction": "long" if direction > 0 else "short",
        "timeframe_minutes": 5,
        "entry_conditions": [
            {
                "indicator": "close",
                "operator": "gt" if direction > 0 else "lt",
                "threshold": 0.0,
                "threshold_indicator": "session_vwap",
            }
        ],
        "exit_rules": [
            {"kind": "stop", "distance": 1.0, "unit": "atr"},
            {"kind": "target", "distance": 2.0, "unit": "atr"},
        ],
    }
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
        self.stats: dict[str, Any] = {}

    def summary(self) -> str:
        """One plain sentence on what the last search did, so an empty result can be understood."""
        s = self.stats
        if not s:
            return "The data miner has not run yet."
        config = self._config
        types = ", ".join(f"{name} x{count}" for name, count in sorted(s["error_types"].items()))
        text = (
            f"Data miner: screened {s['evaluated']} strategies in {s['seconds']:.0f}s"
            f"{' (stopped by its time limit)' if s['timed_out'] else ''}; "
            f"{s['errors']} could not be scored"
            f"{' (first: ' + s['error_sample'] + '; types: ' + types + ')' if types else ''}; "
            f"{s['met_floors']} had enough trades (needs {config.min_fit_trades} early and "
            f"{config.min_check_trades} later; the most seen were {s['max_fit_trades']} and "
            f"{s['max_check_trades']}); best weaker-half profit factor {s['best_score']:.2f}; "
            f"{s['kept']} above 1.0 went to the lab."
        )
        if s["slowest"]:
            text += f" Slowest screen: {s['slowest_seconds']:.0f}s ({s['slowest']})."
        return text

    def run(
        self, rng: random.Random, skip: Callable[[StrategySpec], bool] = lambda _s: False
    ) -> list[tuple[StrategySpec, float]]:
        """Return the best strategies found as (spec, fitness), best first."""
        config = self._config
        started = self._clock()
        deadline = started + config.max_seconds
        scored: dict[str, tuple[StrategySpec, float]] = {}
        stats: dict[str, Any] = {
            "evaluated": 0,
            "errors": 0,
            "error_sample": "",
            "error_types": {},
            "met_floors": 0,
            "max_fit_trades": 0,
            "max_check_trades": 0,
            "best_score": 0.0,
            "timed_out": False,
            "seconds": 0.0,
            "slowest": "",
            "slowest_seconds": 0.0,
            "kept": 0,
        }
        self.stats = stats

        def evaluate(spec: StrategySpec | None) -> None:
            # Breeding can step down to a faster neighbouring timeframe than any searched here.
            if spec is None or spec.timeframe_minutes < min(config.timeframes):
                return
            if self._clock() > deadline:
                stats["timed_out"] = True
                return
            key = spec.model_dump_json()
            if key in scored or skip(spec):
                return
            stats["evaluated"] += 1
            began = self._clock()
            try:
                row = self._screen(spec)
                took = self._clock() - began
                if not stats["slowest"] or took > stats["slowest_seconds"]:
                    stats["slowest_seconds"] = took
                    stats["slowest"] = f"{spec.instrument} {spec.timeframe_minutes}m"
            except Exception as exc:  # noqa: BLE001 - one unusable strategy must not end the search
                stats["errors"] += 1
                kind = type(exc).__name__
                stats["error_types"][kind] = stats["error_types"].get(kind, 0) + 1
                if not stats["error_sample"]:
                    reason = " ".join(str(exc).split())[:100]
                    stats["error_sample"] = f"{type(exc).__name__}: {reason}"
                scored[key] = (spec, 0.0)
                return
            score = fitness(row, config)
            fit, check = row.get("fit") or {}, row.get("check") or {}
            stats["max_fit_trades"] = max(stats["max_fit_trades"], int(fit.get("trades") or 0))
            stats["max_check_trades"] = max(
                stats["max_check_trades"], int(check.get("trades") or 0)
            )
            if score > 0.0:
                stats["met_floors"] += 1
            stats["best_score"] = max(stats["best_score"], score)
            scored[key] = (spec, score)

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
        kept = [(spec, score) for spec, score in ranked if score > 1.0][: config.results]
        stats["kept"] = len(kept)
        stats["seconds"] = max(0.0, self._clock() - started)
        return kept

    def run_with_metadata(
        self,
        rng: random.Random,
        skip: Callable[[StrategySpec], bool] = lambda _s: False,
        *,
        market_study: dict[str, Any] | None = None,
    ) -> list[MinedCandidate]:
        """Return normal template results plus eligible market-study survivors.

        ``run`` remains backwards compatible for callers and tests.  The agent
        uses this provenance-aware form so reports cannot label study ideas as
        generic mined/template candidates.
        """
        template_rows = [
            MinedCandidate(spec, score, "template") for spec, score in self.run(rng, skip)
        ]
        result: list[MinedCandidate] = []
        for row in (market_study or {}).get("survivors", []):
            spec = _study_spec(row)
            if spec is None or skip(spec):
                continue
            try:
                score = fitness(self._screen(spec), self._config)
            except Exception:  # noqa: BLE001 - one research row must not stop mining
                continue
            if score > 1.0:
                result.append(
                    MinedCandidate(
                        spec=spec,
                        score=score,
                        origin="study",
                        event_name=str(row.get("concept") or "unknown_event"),
                    )
                )
        # Study survivors are explicit evidence and therefore take precedence
        # over generic template rows when the result budget is small.
        result.extend(template_rows)
        return result[: self._config.results]
