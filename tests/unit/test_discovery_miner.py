"""The agent can find new strategies from the data alone, with no model and no earlier idea."""

from __future__ import annotations

import asyncio
import random
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_discovery_agent import FakeLab, FakeLLM, _agent, _replies  # noqa: E402
from test_discovery_autonomy import _candles  # noqa: E402

from trader.discovery.miner import Miner, MinerConfig, fitness, random_spec  # noqa: E402
from trader.discovery.study import BacktestBench  # noqa: E402
from trader.lab.spec import StrategySpec  # noqa: E402


def _row(fit_pf: float, check_pf: float, fit_n: int = 100, check_n: int = 60) -> dict[str, Any]:
    return {"fit": {"pf": fit_pf, "trades": fit_n}, "check": {"pf": check_pf, "trades": check_n}}


def test_random_strategies_are_valid_and_varied() -> None:
    rng = random.Random(1)
    specs = [random_spec(rng, ("NSXUSD", "XAUUSD"), (1, 3, 5)) for _ in range(120)]
    valid = [item for item in specs if item is not None]
    assert len(valid) >= 80
    assert len({item.model_dump_json() for item in valid}) >= 60
    assert {item.instrument for item in valid} == {"NSXUSD", "XAUUSD"}
    assert {item.direction for item in valid} == {"long", "short"}


def test_fitness_is_the_weaker_half_and_needs_enough_trades() -> None:
    config = MinerConfig()
    assert fitness(_row(1.8, 1.3), config) == 1.3
    assert fitness(_row(2.0, 0.8), config) == 0.8
    assert fitness(_row(2.0, 2.0, fit_n=10), config) == 0.0
    assert fitness(_row(2.0, 2.0, check_n=3), config) == 0.0
    assert fitness({}, config) == 0.0


def _screen(spec: StrategySpec) -> dict[str, Any]:
    """A pretend market where long, faster-bar, ATR-stop strategies carry an edge."""
    edge = (
        1.0
        + (0.6 if spec.direction == "long" else -0.2)
        + (0.2 if spec.timeframe_minutes == 5 else 0)
    )
    return _row(edge, edge - 0.05)


def test_the_search_breeds_survivors_and_is_repeatable() -> None:
    config = MinerConfig(population=16, generations=3, results=5)
    miner = Miner(_screen, instruments=("XAUUSD",), config=config)
    first = miner.run(random.Random(7))
    again = miner.run(random.Random(7))
    assert first and len(first) <= 5
    assert [spec.model_dump_json() for spec, _ in first] == [
        spec.model_dump_json() for spec, _ in again
    ]
    scores = [score for _, score in first]
    assert scores == sorted(scores, reverse=True) and all(score > 1.0 for score in scores)
    assert all(spec.direction == "long" for spec, _ in first[:2])


def test_the_search_stops_at_its_time_limit_and_survives_a_failing_screen() -> None:
    ticks = iter(range(0, 10_000, 5))
    config = MinerConfig(population=50, generations=5, max_seconds=20.0)
    calls: list[int] = []

    def flaky(spec: StrategySpec) -> dict[str, Any]:
        calls.append(1)
        if len(calls) % 3 == 0:
            raise ValueError("bad data window")
        return _screen(spec)

    miner = Miner(flaky, instruments=("NSXUSD",), config=config, clock=lambda: float(next(ticks)))
    miner.run(random.Random(3))
    assert 0 < len(calls) <= 6  # the clock moves 5 s per look, so about four strategies fit


def test_the_search_skips_strategies_already_tested() -> None:
    seen: list[str] = []

    def screen(spec: StrategySpec) -> dict[str, Any]:
        seen.append(spec.model_dump_json())
        return _screen(spec)

    miner = Miner(screen, instruments=("XAUUSD",), config=MinerConfig(population=8, generations=1))
    miner.run(random.Random(2), skip=lambda _spec: True)
    assert seen == []


def test_provenance_labels_templates_and_surviving_study_events() -> None:
    miner = Miner(
        _screen,
        instruments=("XAUUSD",),
        config=MinerConfig(population=8, generations=1, results=8),
    )
    found = miner.run_with_metadata(
        random.Random(2),
        market_study={
            "survivors": [
                {
                    "instrument": "XAUUSD",
                    "concept": "reject_up_session_vwap",
                    "direction": 1,
                    "verdict": "survives",
                },
                {
                    "instrument": "XAUUSD",
                    "concept": "noise_event",
                    "direction": 1,
                    "verdict": "noise",
                },
                {
                    "instrument": "XAUUSD",
                    "concept": "thin_event",
                    "direction": 1,
                    "verdict": "not_measured",
                },
            ]
        },
    )
    assert found and {item.origin for item in found} >= {"template", "study"}
    assert all(item.event_name != "noise_event" for item in found)
    assert all(item.event_name != "thin_event" for item in found)

    study = miner.run_with_metadata(
        random.Random(2),
        skip=lambda spec: spec.timeframe_minutes == 5,
        market_study={
            "survivors": [
                {
                    "instrument": "XAUUSD",
                    "concept": "reject_up_session_vwap",
                    "direction": 1,
                    "verdict": "survives",
                }
            ]
        },
    )
    # The skip callback is applied to both the template and study candidate;
    # the explicit survivor must never be created from a noise/not_measured row.
    assert not [item for item in study if item.origin == "study"]

    study = miner.run_with_metadata(
        random.Random(3),
        market_study={
            "survivors": [
                {
                    "instrument": "XAUUSD",
                    "concept": "reject_up_session_vwap",
                    "direction": 1,
                    "verdict": "survives",
                }
            ]
        },
    )
    study_rows = [item for item in study if item.origin == "study"]
    assert study_rows and "reject_up_session_vwap" in study_rows[0].event_name


def test_the_bench_scores_a_strategy_on_two_parts_of_the_history() -> None:
    candles = _candles()
    bench = BacktestBench(candle_loader=lambda _i, _t: candles)
    spec = random_spec(random.Random(5), ("XAUUSD",), (5,))
    assert spec is not None
    row = bench.screen(spec)
    assert set(row) == {"fit", "check"}
    assert {"trades", "pf", "reliable"} <= set(row["fit"])


def test_the_agent_tests_what_the_search_finds_without_any_model(tmp_path: Path) -> None:
    class Down(FakeLLM):
        async def complete(self, role: str, messages: Any, schema: Any) -> Any:
            from trader.agents.llm.types import ModelUnavailable

            raise ModelUnavailable("down")

    found = random_spec(random.Random(11), ("XAUUSD",), (5,))
    assert found is not None
    lab = FakeLab()
    agent, _memory, _sent = _agent(tmp_path, Down(_replies()), lab)
    agent._miner = lambda _rng, _skip: [(found, 1.4)]
    report = asyncio.run(agent.run_cycle())
    assert any(item.origin == "mined" for batch in lab.seen for item in batch)
    assert report.candidates_tested >= 1


def test_the_miner_explains_an_empty_result() -> None:
    def broken(spec: StrategySpec) -> dict[str, Any]:
        raise KeyError("no candles for NSXUSD")

    miner = Miner(broken, instruments=("NSXUSD",), config=MinerConfig(population=6, generations=1))
    assert miner.run(random.Random(3)) == []
    text = miner.summary()
    assert "could not be scored (first: KeyError" in text
    assert f"types: KeyError x{miner.stats['errors']}" in text
    assert "0 above 1.0" in text
    assert miner.stats["errors"] == miner.stats["evaluated"] > 0


def test_the_miner_reports_how_many_trades_it_could_find() -> None:
    def thin(spec: StrategySpec) -> dict[str, Any]:
        return _row(1.6, 1.4, fit_n=12, check_n=7)

    miner = Miner(thin, instruments=("XAUUSD",), config=MinerConfig(population=6, generations=1))
    assert miner.run(random.Random(4)) == []
    assert miner.stats["met_floors"] == 0
    assert (miner.stats["max_fit_trades"], miner.stats["max_check_trades"]) == (12, 7)
    assert "most seen were 12 and 7" in miner.summary()


def test_the_cycle_note_carries_the_miner_summary(tmp_path: Path) -> None:
    agent, _memory, _sent = _agent(tmp_path, FakeLLM(_replies()), FakeLab())
    agent._miner = lambda _rng, _skip: []
    agent._miner_report = lambda: "Data miner: screened 5 strategies."
    report = asyncio.run(agent.run_cycle())
    assert "Data miner: screened 5 strategies." in report.notes


def test_the_miner_does_not_search_one_minute_bars_by_default() -> None:
    assert 1 not in MinerConfig().timeframes
    seen = {
        random_spec(random.Random(i), ("XAUUSD",), MinerConfig().timeframes).timeframe_minutes
        for i in range(60)
    }
    assert seen <= {3, 5}


def test_breeding_never_steps_down_to_one_minute_bars() -> None:
    screened: set[int] = set()

    def screen(spec: StrategySpec) -> dict[str, Any]:
        screened.add(spec.timeframe_minutes)
        edge = 1.5 if spec.timeframe_minutes == 3 else 1.2
        return _row(edge, edge)

    for seed in range(5):
        Miner(screen, instruments=("XAUUSD",)).run(random.Random(seed))
    assert 3 in screened
    assert 1 not in screened
