"""The agent decides its own next move: study, modify, merge, combine, research, conclude."""

from __future__ import annotations

import asyncio
import json
import math
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_discovery_agent import (  # noqa: E402
    FakeLab,
    FakeLLM,
    _agent,
    _replies,
    _spec,
)

from trader.agents.llm.types import ModelUnavailable  # noqa: E402
from trader.data.resample import Candle  # noqa: E402
from trader.discovery.models import (  # noqa: E402
    Candidate,
    Decision,
    HypothesisBatch,
    HypothesisDraft,
    TradePlan,
)
from trader.discovery.mutations import merge_specs  # noqa: E402
from trader.discovery.study import (  # noqa: E402
    ANALYSES,
    BacktestBench,
    bucket,
    evidence_plan,
    filter_variants,
    profit_factor,
)
from trader.lab.spec import parse_strategy_spec  # noqa: E402


class SeqLLM(FakeLLM):
    """Gives the agent's decisions one by one; every other role answers as in FakeLLM."""

    def __init__(self, replies: dict[str, Any], decisions: list[Decision]) -> None:
        super().__init__(replies)
        self.decisions = list(decisions)

    async def complete(self, role: str, messages: Any, schema: Any) -> Any:
        if schema is Decision:
            self.calls.append((role, messages[0].content))
            if not self.decisions:
                return SimpleNamespace(value=Decision(action="finish"))
            return SimpleNamespace(value=self.decisions.pop(0))
        return await super().complete(role, messages, schema)


class FakeBench:
    def __init__(self) -> None:
        self.runs: list[tuple[str, list[str]]] = []
        self.pairs: list[tuple[str, str]] = []

    def run(self, candidate: Candidate, analyses: Any) -> dict[str, Any]:
        self.runs.append((candidate.name, list(analyses)))
        return {
            name: {
                "London": {"trades": 80, "pf": 1.4, "reliable": True},
                "asia": {"trades": 90, "pf": 0.7, "reliable": True},
            }
            if name == "by_session"
            else {"ok": True}
            for name in analyses
        }

    def portfolio(self, first: Candidate, second: Candidate) -> dict[str, Any]:
        self.pairs.append((first.name, second.name))
        return {"combined": {"pf": 1.3, "trades": 200}, "daily_pnl_correlation": 0.1}


def _two_strategies() -> dict[str, Any]:
    first = _spec(instrument="XAUUSD")
    second = _spec(
        instrument="XAUUSD",
        entry_conditions=[
            {"indicator": "rsi", "period": 14, "operator": "lt", "threshold": 40.0},
            {"indicator": "atr", "period": 14, "operator": "gt", "threshold": 0.5},
        ],
    )
    return _replies(
        discovery_researcher=HypothesisBatch(
            hypotheses=[
                HypothesisDraft(name="alpha", rationale="a", specs=[json.dumps(first)]),
                HypothesisDraft(name="beta", rationale="b", specs=[json.dumps(second)]),
            ]
        )
    )


def test_the_agent_chooses_studies_modifications_merges_and_plans(tmp_path: Path) -> None:
    modified = _spec(instrument="XAUUSD", session_filters=["london"])
    decisions = [
        Decision(
            action="study",
            target="alpha",
            analyses=["by_session", "monte_carlo"],
            thought="Check which session carries it.",
            wishlist="tick-level spreads",
        ),
        Decision(
            action="modify", target="alpha", specs=[json.dumps(modified)], thought="London only."
        ),
        Decision(action="merge", target="alpha", other="beta", thought="Both must agree."),
        Decision(action="portfolio", target="alpha", other="beta"),
        Decision(
            action="conclude",
            target="alpha",
            plan=TradePlan(
                summary="Trade alpha in London.", trade_when=["London"], confidence="medium"
            ),
        ),
        Decision(action="finish"),
    ]
    lab, bench = FakeLab(), FakeBench()
    agent, _memory, _sent = _agent(tmp_path, SeqLLM(_two_strategies(), decisions), lab)
    agent._bench = bench  # type: ignore[assignment]
    report = asyncio.run(agent.run_cycle())
    assert ("alpha", ["by_session", "monte_carlo"]) in bench.runs
    assert bench.pairs == [("alpha", "beta")]
    origins = {item.origin for batch in lab.seen for item in batch}
    assert {"agent", "merge"} <= origins
    merged = next(i for b in lab.seen for i in b if i.origin == "merge")
    assert len(merged.spec["entry_conditions"]) >= 2
    record = next(item for item in report.studies if item.name == "alpha")
    assert record.plan.summary == "Trade alpha in London."
    assert {item.origin for item in record.variants} >= {"agent", "merge"}
    assert record.portfolios and record.portfolios[0]["with"] == "beta"
    assert "tick-level spreads" in report.wishlist
    text = report.markdown()
    assert "Trade alpha in London." in text and "What the agent asked for" in text


def test_a_bad_or_unknown_action_target_does_not_stop_the_cycle(tmp_path: Path) -> None:
    decisions = [
        Decision(action="study", target="no such strategy"),
        Decision(action="modify", target="alpha", specs=["{not json"]),
        Decision(action="merge", target="alpha", other="nobody"),
    ]
    agent, _memory, _sent = _agent(tmp_path, SeqLLM(_two_strategies(), decisions), FakeLab())
    agent._bench = FakeBench()  # type: ignore[assignment]
    report = asyncio.run(agent.run_cycle())
    assert report.specs_rejected_as_invalid >= 1
    assert report.studies  # the fallback still studied the best strategies


def test_the_agent_cannot_exceed_its_step_budget(tmp_path: Path) -> None:
    decisions = [Decision(action="study", target="alpha") for _ in range(20)]
    llm = SeqLLM(_two_strategies(), decisions)
    agent, _memory, _sent = _agent(tmp_path, llm, FakeLab(), autonomy_steps=3)
    bench = FakeBench()
    agent._bench = bench  # type: ignore[assignment]
    asyncio.run(agent.run_cycle())
    assert sum(1 for name, _ in bench.runs if name == "alpha") <= 4  # 3 decisions + fallback


def test_without_a_model_the_best_strategies_are_still_studied_and_planned(tmp_path: Path) -> None:
    class Down(SeqLLM):
        async def complete(self, role: str, messages: Any, schema: Any) -> Any:
            if schema is Decision:
                raise ModelUnavailable("down")
            return await FakeLLM.complete(self, role, messages, schema)

    agent, _memory, _sent = _agent(tmp_path, Down(_two_strategies(), []), FakeLab())
    bench = FakeBench()
    agent._bench = bench  # type: ignore[assignment]
    report = asyncio.run(agent.run_cycle())
    assert report.studies
    studies = [names for _name, names in bench.runs if len(names) > 4]  # the rest are diagnoses
    assert studies and all(set(ANALYSES) <= set(names) for names in studies)
    assert all(item.plan.summary for item in report.studies)
    assert any(item.variants for item in report.studies)  # London filter tried from the data


def test_merge_requires_the_same_market_direction_and_stays_within_limits() -> None:
    a = parse_strategy_spec(_spec(instrument="XAUUSD"))
    b = parse_strategy_spec(
        _spec(
            instrument="XAUUSD",
            entry_conditions=[
                {"indicator": "atr", "period": 14, "operator": "gt", "threshold": 1.0}
            ],
        )
    )
    merged = merge_specs(a, b)
    assert merged is not None and len(merged.entry_conditions) == 2
    assert merge_specs(a, parse_strategy_spec(_spec(instrument="NSXUSD"))) is None
    assert merge_specs(a, a) is None


def test_evidence_plan_and_filters_come_from_reliable_buckets_only() -> None:
    history = {
        "by_session": {
            "london": {"trades": 80, "pf": 1.4, "reliable": True},
            "asia": {"trades": 90, "pf": 0.7, "reliable": True},
            "new_york": {"trades": 5, "pf": 3.0, "reliable": False},
        }
    }
    plan = evidence_plan(history)
    assert any("london" in item for item in plan.trade_when)
    assert any("asia" in item for item in plan.stay_out_when)
    assert not any("new_york" in item for item in plan.trade_when)
    variants = filter_variants(parse_strategy_spec(_spec(instrument="XAUUSD")), history)
    assert [v.session_filters for v in variants] == [("london",)]


def test_profit_factor_and_buckets() -> None:
    assert profit_factor([2.0, -1.0, 1.0]) == 3.0
    assert profit_factor([1.0]) == 99.0
    assert profit_factor([]) == 0.0
    assert bucket([])["trades"] == 0


def _candles(count: int = 6000) -> list[Candle]:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    out: list[Candle] = []
    price = 100.0
    for i in range(count):
        price += math.sin(i / 37.0) * 0.4 + math.cos(i / 11.0) * 0.2
        out.append(
            Candle(
                ts_utc=start + timedelta(minutes=i),
                open=price,
                high=price + 0.3,
                low=price - 0.3,
                close=price + math.sin(i) * 0.1,
                volume=1.0,
            )
        )
    return out


def test_the_bench_runs_every_analysis_without_the_holdout() -> None:
    candles = _candles()
    bench = BacktestBench(candle_loader=lambda _i, _t: candles, monte_carlo_runs=50)
    spec = parse_strategy_spec(_spec(instrument="XAUUSD", timeframe_minutes=5))
    candidate = Candidate(
        spec_hash="h",
        spec=spec.model_dump(mode="json"),
        instrument="XAUUSD",
        timeframe_minutes=5,
        origin="research",
        name="x",
    )
    result = bench.run(candidate, [*ANALYSES, "not_an_analysis"])
    assert set(ANALYSES) <= set(result)
    assert result["not_an_analysis"] == {"error": "unknown analysis"}
    assert not any("error" in value for name, value in result.items() if name in ANALYSES), result
    again = bench.portfolio(candidate, candidate)
    assert {"first", "second", "combined", "daily_pnl_correlation"} <= set(again)
