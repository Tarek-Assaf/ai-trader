"""Judge candidates with the Strategy Lab; the agent has no other way to score a strategy."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from trader.discovery.models import Candidate, Outcome
from trader.lab.ledger import ExperimentLedger, ExperimentRecord
from trader.lab.spec import StrategySpec, parse_strategy_spec
from trader.lab.validator import strategy_hash

# Short names used by the agent and its reports, and the lab's metric names behind them.
_METRIC_ALIASES = {
    "oos_pf": "out_of_sample_profit_factor",
    "holdout_pf": "holdout_profit_factor",
    "max_dd": "backtest_drawdown_pct",
}


def prior_trial_ledger(tested: Iterable[str]) -> ExperimentLedger:
    """A lab ledger that already counts every strategy tested before.

    One ledger shared by all lab runs of a cycle keeps Gate 1's multiple-testing correction
    counting every attempt, not only those in the latest small batch.
    """
    now = datetime.now(UTC)
    return ExperimentLedger(
        ExperimentRecord(
            strategy_hash=digest,
            parameters={"source": "discovery_memory"},
            data_start=now,
            data_end=now,
            metrics={},
            proposer="discovery",
        )
        for digest in tested
    )


class Evaluator(Protocol):
    def evaluate(self, candidates: Sequence[Candidate]) -> dict[str, Outcome]: ...


def candidate_hash(spec: StrategySpec) -> str:
    """The same digest the lab ledger uses, so outcomes map back to candidates."""
    return strategy_hash(spec.model_dump(mode="json"))


class LabEvaluator:
    """Run candidates through ``LabRunner`` (OOS, sealed holdout, Gate 1, cost stress)."""

    def __init__(
        self,
        *,
        runner_factory: Callable[[Callable[[str, int], Sequence[tuple[str, StrategySpec]]]], Any],
        workers: int | None = None,
        progress_path: str | Path | None = None,
        stop_file: str | Path | None = None,
    ) -> None:
        self._runner_factory = runner_factory
        self._workers = workers
        self._progress_path = progress_path
        self._stop_file = stop_file

    def evaluate(self, candidates: Sequence[Candidate]) -> dict[str, Outcome]:
        groups: dict[tuple[str, int], list[tuple[str, StrategySpec]]] = {}
        for item in candidates:
            spec = parse_strategy_spec(item.spec)
            groups.setdefault((item.instrument, item.timeframe_minutes), []).append(
                (f"discovery:{item.origin}", spec)
            )
        if not groups:
            return {}
        runner = self._runner_factory(
            lambda instrument, timeframe: groups.get((instrument, timeframe), ())
        )
        result = runner.run(
            instruments=sorted({key[0] for key in groups}),
            timeframes=sorted({key[1] for key in groups}),
            idea_sources=("discovery",),
            max_ideas=max(len(candidates), 1),
            workers=self._workers,
            force=True,
            progress_path=self._progress_path,
            stop_file=self._stop_file,
        )
        outcomes: dict[str, Outcome] = {}
        for attempt in result.attempts:
            verdict = {"pass": "passed_gate1", "fail": "rejected", "error": "error"}.get(
                attempt.verdict, attempt.verdict
            )
            outcomes[attempt.strategy_hash] = Outcome(
                spec_hash=attempt.strategy_hash,
                verdict=verdict,
                reason=attempt.reason,
                metrics=_plain(attempt.metrics),
            )
        return outcomes


def _plain(metrics: Mapping[str, Any]) -> dict[str, Any]:
    kept: dict[str, Any] = {}
    for key, value in metrics.items():
        if isinstance(value, bool | int | float | str) or value is None:
            kept[str(key)] = value
    for short, full in _METRIC_ALIASES.items():
        if full in kept:
            kept[short] = kept[full]
    return kept
