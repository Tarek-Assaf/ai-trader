"""What goes into the model and the lab: sized requests, real metric names, a sealed holdout."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_discovery_agent import (  # noqa: E402
    FakeLab,
    FakeLLM,
    _agent,
    _doc,
    _replies,
    _spec,
)
from test_discovery_autonomy import FakeBench, SeqLLM  # noqa: E402

from trader.agents.llm.types import Message, ModelUnavailable, request_bytes  # noqa: E402
from trader.discovery.agent import GRAMMAR  # noqa: E402
from trader.discovery.budget import fit_payload, model_metrics, model_reason  # noqa: E402
from trader.discovery.evaluator import (  # noqa: E402
    LabEvaluator,
    candidate_hash,
    prior_trial_ledger,
)
from trader.discovery.memory import DiscoveryMemory  # noqa: E402
from trader.discovery.models import (  # noqa: E402
    Candidate,
    Decision,
    Outcome,
    ResearchDocument,
)
from trader.lab.metrics import gate1_metrics  # noqa: E402
from trader.lab.spec import parse_strategy_spec  # noqa: E402

LIMIT = 16_000  # the smallest max_input_tokens a discovery request can be routed to


def _long_docs(count: int = 12, start: int = 0) -> list[ResearchDocument]:
    """Abstracts as long as the sources allow, with characters that grow when encoded."""
    return [
        _doc(f"https://arxiv.org/abs/{index}").model_copy(
            update={"summary": ('The "intraday" effect\n' * 200)[:2500], "title": "T" * 300}
        )
        for index in range(start, start + count)
    ]


def _sizes(llm: FakeLLM) -> list[int]:
    return [request_bytes((Message(role="user", content=text),)) for _role, text in llm.calls]


def test_a_full_set_of_long_sources_still_fits_and_is_tested(tmp_path: Path) -> None:
    llm = FakeLLM(_replies())
    lab = FakeLab()
    agent, memory, _sent = _agent(tmp_path, llm, lab, docs=_long_docs())
    report = asyncio.run(agent.run_cycle())
    assert len(report.documents) == 12
    assert all(size <= LIMIT for size in _sizes(llm))
    assert any(role == "discovery_researcher" for role, _text in llm.calls)
    assert report.candidates_tested > 0
    assert memory.url_seen("https://arxiv.org/abs/0")


def test_the_client_limit_wins_over_the_default(tmp_path: Path) -> None:
    class Small(FakeLLM):
        def input_limit(self, role: str) -> int:
            return 9_000

    llm = Small(_replies())
    agent, _memory, _sent = _agent(tmp_path, llm, FakeLab(), docs=_long_docs())
    report = asyncio.run(agent.run_cycle())
    assert all(size <= 9_000 for size in _sizes(llm))
    assert report.candidates_tested > 0


def test_a_request_that_cannot_fit_is_skipped_without_losing_the_model(tmp_path: Path) -> None:
    llm = FakeLLM(_replies())
    agent, _memory, _sent = _agent(tmp_path, llm, FakeLab(), max_request_bytes=200)
    report = asyncio.run(agent.run_cycle())
    assert llm.calls == []
    assert report.llm_available is True
    assert any("input budget" in note for note in report.notes)


def test_trimming_keeps_tasks_and_specs_whole() -> None:
    spec = json.dumps(_spec())
    payload = {
        "task": "t" * 400,
        "grammar": GRAMMAR,
        "results": [{"spec": spec, "name": str(index)} for index in range(30)],
        "lessons_so_far": [f"{index}" + "x" * 500 for index in range(12)],
    }
    fitted = fit_payload(payload, lambda data: len(json.dumps(data)) < 5_000)
    assert fitted is not None
    assert fitted["task"] == payload["task"] and fitted["grammar"] == GRAMMAR
    assert all(item["spec"] == spec for item in fitted["results"])
    assert fitted["results"][0]["name"] == "0"  # the best results are kept
    assert fitted["lessons_so_far"][-1].startswith("11")  # and the newest lessons
    assert len(payload["results"]) == 30  # the caller's payload is not changed


def test_sources_the_model_never_received_are_read_again_later(tmp_path: Path) -> None:
    replies = _replies(discovery_researcher=ModelUnavailable("model endpoint returned HTTP 400"))
    agent, memory, _sent = _agent(tmp_path, FakeLLM(replies), FakeLab())
    report = asyncio.run(agent.run_cycle())
    assert not memory.url_seen("https://arxiv.org/abs/1")
    assert any("HTTP 400" in note for note in report.notes)


def test_later_research_reads_new_sources_after_a_full_first_pass(tmp_path: Path) -> None:
    class Growing:
        name = "arxiv"
        calls = 0

        def search(self, query: str) -> list[ResearchDocument]:
            self.calls += 1
            return _long_docs(12, start=100 * self.calls)

    llm = SeqLLM(_replies(), [Decision(action="research", queries=["gold volatility"])])
    agent, _memory, _sent = _agent(tmp_path, llm, FakeLab())
    agent._arxiv = Growing()  # type: ignore[assignment]
    agent._bench = FakeBench()  # type: ignore[assignment]
    report = asyncio.run(agent.run_cycle())
    prompts = [text for role, text in llm.calls if role == "discovery_researcher"]
    assert len(prompts) == 2
    assert "abs/200" in prompts[1] and "abs/100" not in prompts[1]
    assert len(report.documents) == 24


def test_holdout_results_never_reach_the_model(tmp_path: Path) -> None:
    class Held(FakeLab):
        def evaluate(self, candidates: Any) -> dict[str, Outcome]:
            return {
                key: value.model_copy(
                    update={
                        "reason": "holdout_profit_factor_below_gate,too_few_trades",
                        "metrics": {
                            **value.metrics,
                            "holdout_pf": 7.7771,
                            "holdout_profit_factor": 7.7771,
                        },
                    }
                )
                for key, value in super().evaluate(candidates).items()
            }

    decisions = [Decision(action="study", target="Gold dip reversal")]
    llm = SeqLLM(_replies(), decisions)
    agent, memory, _sent = _agent(tmp_path, llm, Held())
    agent._bench = FakeBench()  # type: ignore[assignment]
    report = asyncio.run(agent.run_cycle())
    asyncio.run(agent.run_cycle())  # the second cycle plans from what was remembered
    for _role, text in llm.calls:
        assert "7.7771" not in text
        assert "holdout_profit_factor" not in text and "holdout_pf" not in text
    assert any("too_few_trades" in text for _role, text in llm.calls)
    assert report.closest[0].holdout_pf == 7.7771  # the owner still sees it
    assert not any("holdout" in lesson for lesson in memory.data["lessons"])


def test_saved_lessons_that_name_the_holdout_are_not_handed_back(tmp_path: Path) -> None:
    memory = DiscoveryMemory(tmp_path / "memory.json")
    memory.remember_lesson("Most rejections: holdout_profit_factor_below_gate (3 of 4).")
    memory.remember_lesson("Session filters helped.")
    assert memory.lessons(1) == ["Session filters helped."]
    assert len(memory.data["lessons"]) == 2


def test_model_views_drop_only_holdout_fields() -> None:
    assert model_metrics({"holdout_pf": 1, "trades": 2}) == {"trades": 2}
    assert model_reason("a,holdout_read_failed,b") == "a,b"


def test_lab_metric_names_reach_the_agent_under_its_short_names() -> None:
    from types import SimpleNamespace

    from trader.lab.backtest import BacktestResult

    empty = BacktestResult(
        instrument="NSXUSD",
        direction="long",
        schema_version=1,
        trades=(),
        equity_curve=(),
        starting_equity=1.0,
        ending_equity=1.0,
        gross_pnl=0.0,
        total_costs=0.0,
        net_pnl=0.0,
        max_drawdown=0.0,
        cost_model="test",
        cost_stress_pct=0.0,
        walk_forward=(),
    )
    metrics = {**gate1_metrics(empty), "out_of_sample_profit_factor": 1.25}

    spec = parse_strategy_spec(_spec())
    digest = candidate_hash(spec)
    attempt = SimpleNamespace(strategy_hash=digest, verdict="fail", reason="x", metrics=metrics)

    class Runner:
        def run(self, **_kwargs: Any) -> Any:
            return SimpleNamespace(attempts=(attempt,))

    candidate = Candidate(
        spec_hash=digest,
        spec=spec.model_dump(mode="json"),
        instrument="NSXUSD",
        timeframe_minutes=5,
        origin="research",
        name="x",
    )
    found = LabEvaluator(runner_factory=lambda _ideas: Runner()).evaluate([candidate])
    seen = found[digest].metrics
    assert seen["oos_pf"] == 1.25
    assert seen["holdout_pf"] == metrics["holdout_profit_factor"]
    assert seen["max_dd"] == metrics["backtest_drawdown_pct"]


def test_earlier_cycles_count_as_trials_in_the_lab_ledger() -> None:
    ledger = prior_trial_ledger({"a": {}, "b": {}})
    assert {item.strategy_hash for item in ledger.records()} == {"a", "b"}
    assert all("pipeline" not in item.parameters for item in ledger.records())
    assert not any(item.holdout_accessed for item in ledger.records())
