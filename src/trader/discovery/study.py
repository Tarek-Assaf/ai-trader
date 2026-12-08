"""Measurement tools for the discovery agent's per-strategy studies.

The language model decides *which* analyses to run and what they mean; this module only runs them,
deterministically, through the Strategy Lab backtester.  It sees only the lab's in-sample slice of
the non-holdout candles, so searching and studying never touch Gate 1's out-of-sample bars.  It
never opens the sealed holdout (the backtester refuses it), calls no broker and executes no
generated code.
"""

from __future__ import annotations

import math
import random
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol, get_args

from trader.analysis.indicators import session_tags
from trader.data.resample import Candle
from trader.discovery.models import AnalysisKind, Candidate, TradePlan
from trader.lab.backtest import BacktestResult, BacktestTrade, CostModel, run_backtest
from trader.lab.engine import IndicatorCache
from trader.lab.spec import ExitRule, StopExit, StrategySpec, TargetExit, parse_strategy_spec
from trader.lab.split import train_bar_count

ANALYSES: tuple[str, ...] = get_args(AnalysisKind)
MIN_BUCKET_TRADES = 30
MAX_PF = 99.0


class Bench(Protocol):
    """What the agent may call to measure strategies."""

    def run(self, candidate: Candidate, analyses: Sequence[str]) -> dict[str, Any]: ...

    def portfolio(self, first: Candidate, second: Candidate) -> dict[str, Any]: ...


def profit_factor(values: Sequence[float]) -> float:
    gains = sum(value for value in values if value > 0)
    losses = -sum(value for value in values if value < 0)
    if losses <= 0:
        return MAX_PF if gains > 0 else 0.0
    return min(gains / losses, MAX_PF)


def bucket(trades: Sequence[BacktestTrade]) -> dict[str, Any]:
    values = [item.net_pnl for item in trades]
    count = len(values)
    return {
        "trades": count,
        "pf": round(profit_factor(values), 3),
        "win_rate": round(sum(1 for value in values if value > 0) / count, 3) if count else 0.0,
        "avg_pnl": round(sum(values) / count, 4) if count else 0.0,
        "net": round(sum(values), 2),
        "reliable": count >= MIN_BUCKET_TRADES,
    }


def _group(
    trades: Sequence[BacktestTrade], key: Callable[[BacktestTrade], Sequence[str] | str]
) -> dict[str, Any]:
    groups: dict[str, list[BacktestTrade]] = defaultdict(list)
    for item in trades:
        keys = key(item)
        for name in (keys,) if isinstance(keys, str) else keys:
            groups[name].append(item)
    return {name: bucket(items) for name, items in sorted(groups.items())}


def _longest_streak(values: Sequence[float], losing: bool) -> int:
    best = run = 0
    for value in values:
        run = run + 1 if (value < 0 if losing else value > 0) else 0
        best = max(best, run)
    return best


def _scaled(rule: ExitRule, factor: float) -> ExitRule:
    if isinstance(rule, StopExit | TargetExit):
        return rule.model_copy(update={"distance": round(rule.distance * factor, 6)})
    return rule


class BacktestBench:
    """Run studies for one candidate at a time on cached in-sample (never holdout) candles."""

    def __init__(
        self,
        *,
        candle_loader: Callable[[str, int], Sequence[Candle]],
        cost_model: CostModel | None = None,
        size: float = 1.0,
        monte_carlo_runs: int = 500,
    ) -> None:
        self._loader = candle_loader
        self._costs = cost_model
        self._size = size
        self._runs = monte_carlo_runs
        self._histories: dict[tuple[str, int], Sequence[Candle]] = {}
        self._caches: dict[tuple[str, int], tuple[Sequence[Candle], IndicatorCache]] = {}
        self._results: dict[tuple[str, float], BacktestResult] = {}
        self._slices: dict[tuple[str, int, str], tuple[Sequence[Candle], IndicatorCache]] = {}

    # -- plumbing ----------------------------------------------------------------------------
    def _history(self, instrument: str, timeframe: int) -> Sequence[Candle]:
        """The lab's in-sample candles for one series, loaded once."""
        key = (instrument, timeframe)
        if key not in self._histories:
            history = self._loader(instrument, timeframe)
            self._histories[key] = history[: train_bar_count(len(history))]
        return self._histories[key]

    def candles(self, instrument: str, timeframe: int) -> Sequence[Candle]:
        """The lab's in-sample candles (never the sealed holdout) for read-only market studies."""
        return self._history(instrument, timeframe)

    def round_trip_cost(self, instrument: str) -> float:
        """Spread plus slippage both ways, in price points, from the lab's pessimistic costs."""
        if self._costs is None:
            return 0.0
        spread = float(self._costs.spread_points.get(instrument, 0.0))
        slip = float(self._costs.slippage_points.get(instrument, 0.0))
        return spread + 2 * slip

    def _frame(self, instrument: str, timeframe: int) -> tuple[Sequence[Candle], IndicatorCache]:
        key = (instrument, timeframe)
        if key not in self._caches:
            candles = self._history(instrument, timeframe)
            self._caches[key] = (candles, IndicatorCache.from_candles(candles, timeframe))
        return self._caches[key]

    def _backtest(self, spec: StrategySpec, stress: float = 0.0) -> BacktestResult:
        key = (spec.model_dump_json(), stress)
        if key not in self._results:
            candles, cache = self._frame(spec.instrument, spec.timeframe_minutes)
            if len(self._results) > 64:
                self._results.clear()
            self._results[key] = run_backtest(
                spec,
                candles,
                cost_model=self._costs,
                size=self._size,
                cost_stress_pct=stress,
                indicator_cache=cache,
            )
        return self._results[key]

    def screen(self, spec: StrategySpec, fraction: float = 0.6) -> dict[str, Any]:
        """Score a strategy on an earlier and a later part of the lab's in-sample history."""
        # Screening works on the two parts only: building the whole-history frame here would
        # resample every bar a second time and keep a copy that no screen reads.
        candles = self._history(spec.instrument, spec.timeframe_minutes)
        cut = int(len(candles) * fraction)
        out: dict[str, Any] = {}
        for label, part in (("fit", candles[:cut]), ("check", candles[cut:])):
            key = (spec.instrument, spec.timeframe_minutes, label)
            if key not in self._slices:
                self._slices[key] = (
                    part,
                    IndicatorCache.from_candles(part, spec.timeframe_minutes),
                )
            window, cache = self._slices[key]
            result = run_backtest(
                spec,
                window,
                cost_model=self._costs,
                size=self._size,
                indicator_cache=cache,
            )
            out[label] = bucket(result.trades)
        return out

    # -- the agent's entry point -------------------------------------------------------------
    def run(self, candidate: Candidate, analyses: Sequence[str]) -> dict[str, Any]:
        spec = parse_strategy_spec(candidate.spec)
        base = self._backtest(spec)
        out: dict[str, Any] = {}
        for name in dict.fromkeys(analyses):
            if name not in ANALYSES:
                out[name] = {"error": "unknown analysis"}
                continue
            try:
                out[name] = getattr(self, f"_a_{name}")(spec, base)
            except Exception as exc:  # noqa: BLE001 - one failed measurement must not stop a study
                out[name] = {"error": type(exc).__name__}
        return out

    # -- analyses ----------------------------------------------------------------------------
    def _a_overview(self, spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        stats = bucket(base.trades)
        stats.update(
            {
                "net_pnl": round(base.net_pnl, 2),
                "total_costs": round(base.total_costs, 2),
                "max_drawdown": round(base.max_drawdown, 4),
                "cost_model": base.cost_model,
                "first_trade": base.trades[0].entry_time_utc.isoformat() if base.trades else None,
                "last_trade": base.trades[-1].entry_time_utc.isoformat() if base.trades else None,
                "pnl_unit": "price points per 1.0 size",
            }
        )
        return stats

    def _a_by_session(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(base.trades, lambda t: session_tags(t.entry_time_utc))

    def _a_by_hour(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(base.trades, lambda t: f"{t.entry_time_utc.hour:02d}h")

    def _a_by_weekday(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(
            base.trades,
            lambda t: ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[t.entry_time_utc.weekday()],
        )

    def _a_by_month(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(base.trades, lambda t: f"{t.entry_time_utc.month:02d}")

    def _a_by_year(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(base.trades, lambda t: str(t.entry_time_utc.year))

    def _regime_of(
        self, spec: StrategySpec, trades: Sequence[BacktestTrade], kind: str
    ) -> dict[int, str]:
        _candles, cache = self._frame(spec.instrument, spec.timeframe_minutes)
        series = cache.trend() if kind == "trend" else cache.volatility()
        stamps = [bar.ts_utc for bar in cache.bars]
        found: dict[int, str] = {}
        for position, item in enumerate(trades):
            index = bisect_right(stamps, item.entry_time_utc) - 2  # the closed bar before entry
            found[position] = (series[index] if 0 <= index < len(series) else None) or "unknown"
        return found

    def _by_regime(self, spec: StrategySpec, base: BacktestResult, kind: str) -> dict[str, Any]:
        labels = self._regime_of(spec, base.trades, kind)
        groups: dict[str, list[BacktestTrade]] = defaultdict(list)
        for position, item in enumerate(base.trades):
            groups[labels[position]].append(item)
        return {name: bucket(items) for name, items in sorted(groups.items())}

    def _a_by_trend_regime(self, spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return self._by_regime(spec, base, "trend")

    def _a_by_volatility_regime(self, spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return self._by_regime(spec, base, "volatility")

    def _a_walk_forward_stability(
        self, _spec: StrategySpec, base: BacktestResult
    ) -> dict[str, Any]:
        trades = base.trades
        if len(trades) < 10:
            return {"segments": [], "note": "too few trades"}
        start, end = trades[0].entry_time_utc, trades[-1].entry_time_utc
        span = (end - start) / 6 or (end - start)
        segments: list[dict[str, Any]] = []
        for number in range(6):
            lo, hi = start + span * number, start + span * (number + 1)
            part = [
                t
                for t in trades
                if lo <= t.entry_time_utc < hi or (number == 5 and t.entry_time_utc == hi)
            ]
            segments.append({"segment": number + 1, "from": lo.date().isoformat(), **bucket(part)})
        usable = [s for s in segments if s["trades"] >= 5]
        return {
            "segments": segments,
            "profitable_segments": sum(1 for s in usable if s["pf"] > 1.0),
            "usable_segments": len(usable),
        }

    def _a_cost_stress(self, spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        rows: dict[str, Any] = {"+0%": bucket(base.trades)}
        for stress in (50.0, 100.0, 200.0):
            rows[f"+{int(stress)}%"] = bucket(self._backtest(spec, stress).trades)
        return rows

    def _a_parameter_sensitivity(self, spec: StrategySpec, _base: BacktestResult) -> dict[str, Any]:
        rows: dict[str, Any] = {}
        for factor in (0.5, 0.75, 1.25, 1.5):
            variant = spec.model_copy(
                update={"exit_rules": tuple(_scaled(rule, factor) for rule in spec.exit_rules)}
            )
            rows[f"stop_and_target_x{factor}"] = bucket(self._backtest(variant).trades)
        return rows

    def _a_exit_reasons(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        return _group(base.trades, lambda t: t.exit_reason)

    def _a_holding_time(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        minutes = sorted(
            (t.exit_time_utc - t.entry_time_utc).total_seconds() / 60 for t in base.trades
        )
        if not minutes:
            return {}

        def pick(q: float) -> float:
            return round(minutes[min(len(minutes) - 1, int(q * len(minutes)))], 1)

        return {"minutes_p10": pick(0.1), "minutes_median": pick(0.5), "minutes_p90": pick(0.9)}

    def _a_streaks_and_drawdown(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        values = [t.net_pnl for t in base.trades]
        days: dict[str, float] = defaultdict(float)
        for item in base.trades:
            days[item.exit_time_utc.date().isoformat()] += item.net_pnl
        weeks = (
            max((base.trades[-1].entry_time_utc - base.trades[0].entry_time_utc).days / 7, 1)
            if base.trades
            else 1
        )
        return {
            "max_drawdown": round(base.max_drawdown, 4),
            "longest_losing_streak": _longest_streak(values, True),
            "longest_winning_streak": _longest_streak(values, False),
            "worst_day": round(min(days.values()), 2) if days else 0.0,
            "best_day": round(max(days.values()), 2) if days else 0.0,
            "trades_per_week": round(len(values) / weeks, 2),
        }

    def _a_monte_carlo(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        values = [t.net_pnl for t in base.trades]
        if len(values) < 20:
            return {"note": "too few trades"}
        rng = random.Random(0)
        finals: list[float] = []
        drawdowns: list[float] = []
        for _ in range(self._runs):
            running = peak = worst = 0.0
            for value in rng.choices(values, k=len(values)):
                running += value
                peak = max(peak, running)
                worst = max(worst, peak - running)
            finals.append(running)
            drawdowns.append(worst)
        finals.sort()
        drawdowns.sort()
        runs = len(finals)
        return {
            "runs": runs,
            "probability_of_profit": round(sum(1 for v in finals if v > 0) / runs, 3),
            "final_pnl_p5": round(finals[int(0.05 * runs)], 2),
            "final_pnl_median": round(finals[runs // 2], 2),
            "drawdown_p50_points": round(drawdowns[runs // 2], 2),
            "drawdown_p95_points": round(drawdowns[int(0.95 * runs)], 2),
        }

    def portfolio(self, first: Candidate, second: Candidate) -> dict[str, Any]:
        """Trade the two strategies together: combined result, overlap and daily correlation."""
        runs = [self._backtest(parse_strategy_spec(item.spec)) for item in (first, second)]
        daily: list[dict[str, float]] = []
        for result in runs:
            days: dict[str, float] = defaultdict(float)
            for item in result.trades:
                days[item.exit_time_utc.date().isoformat()] += item.net_pnl
            daily.append(days)
        every = sorted(set(daily[0]) | set(daily[1]))
        left = [daily[0].get(day, 0.0) for day in every]
        right = [daily[1].get(day, 0.0) for day in every]
        combined = sorted((t for r in runs for t in r.trades), key=lambda t: t.exit_time_utc)
        running = peak = worst = 0.0
        for item in combined:
            running += item.net_pnl
            peak = max(peak, running)
            worst = max(worst, peak - running)
        return {
            "first": bucket(runs[0].trades),
            "second": bucket(runs[1].trades),
            "combined": {**bucket(combined), "max_drawdown_points": round(worst, 2)},
            "daily_pnl_correlation": _correlation(left, right),
        }

    def _a_concentration(self, _spec: StrategySpec, base: BacktestResult) -> dict[str, Any]:
        values = sorted((t.net_pnl for t in base.trades), reverse=True)
        gains = sum(v for v in values if v > 0)
        if not values or gains <= 0:
            return {}
        top = max(1, len(values) // 20)
        return {
            "top_5pct_trades_share_of_gross_profit": round(
                sum(v for v in values[:top] if v > 0) / gains, 3
            ),
            "profit_without_top_5pct": round(sum(values[top:]), 2),
            "median_trade": round(values[len(values) // 2], 4),
        }


def evidence_plan(history: Mapping[str, Any]) -> TradePlan:
    """Fallback plan from measured buckets when no language model is available."""
    good: list[str] = []
    bad: list[str] = []
    for analysis in ("by_session", "by_trend_regime", "by_volatility_regime"):
        for name, row in (history.get(analysis) or {}).items():
            if not isinstance(row, dict) or not row.get("reliable"):
                continue
            label = (
                f"{analysis[3:].replace('_', ' ')}: {name} (PF {row['pf']}, {row['trades']} trades)"
            )
            if row["pf"] >= 1.15:
                good.append(label)
            elif row["pf"] < 0.95:
                bad.append(label)
    stress = history.get("cost_stress") or {}
    robust = bool(stress.get("+100%", {}).get("pf", 0) > 1.0) if stress else False
    return TradePlan(
        summary="Plan from measured buckets only (the model was unavailable).",
        trade_when=good[:6],
        stay_out_when=bad[:6],
        risk_notes=["Survives doubled costs." if robust else "Not shown to survive doubled costs."],
        confidence="low",
        paper_ready=False,
    )


def filter_variants(spec: StrategySpec, history: Mapping[str, Any]) -> list[StrategySpec]:
    """Session and regime filters suggested by the strongest reliable buckets."""
    out: list[StrategySpec] = []
    sessions = [
        name
        for name, row in (history.get("by_session") or {}).items()
        if isinstance(row, dict) and row.get("reliable") and row["pf"] >= 1.15 and name != "closed"
    ]
    regimes = [
        name
        for key in ("by_trend_regime", "by_volatility_regime")
        for name, row in (history.get(key) or {}).items()
        if isinstance(row, dict) and row.get("reliable") and row["pf"] >= 1.15 and name != "unknown"
    ]
    if sessions and not spec.session_filters:
        out.append(spec.model_copy(update={"session_filters": tuple(sessions[:2])}))
    if regimes and not spec.regime_filters:
        out.append(spec.model_copy(update={"regime_filters": tuple(regimes[:1])}))
    return out


def finite(value: Any) -> bool:
    return isinstance(value, int | float) and math.isfinite(value)


def _correlation(left: Sequence[float], right: Sequence[float]) -> float | None:
    count = len(left)
    if count < 10:
        return None
    mean_l, mean_r = sum(left) / count, sum(right) / count
    cov = sum((a - mean_l) * (b - mean_r) for a, b in zip(left, right, strict=True))
    var_l = sum((a - mean_l) ** 2 for a in left)
    var_r = sum((b - mean_r) ** 2 for b in right)
    if var_l <= 0 or var_r <= 0:
        return None
    return round(cov / math.sqrt(var_l * var_r), 3)
