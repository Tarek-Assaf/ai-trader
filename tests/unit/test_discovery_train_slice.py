"""Searching and studying must never look at the bars Gate 1 later calls out-of-sample."""

from __future__ import annotations

import random
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_discovery_autonomy import _candles  # noqa: E402

from trader.discovery import memory as memory_module  # noqa: E402
from trader.discovery import study as study_module  # noqa: E402
from trader.discovery.memory import DiscoveryMemory  # noqa: E402
from trader.discovery.miner import random_spec  # noqa: E402
from trader.discovery.study import BacktestBench  # noqa: E402
from trader.lab.split import train_bar_count  # noqa: E402


def test_the_split_is_the_labs_eighty_percent() -> None:
    assert train_bar_count(6000) == 4800
    assert train_bar_count(11) == 8
    assert train_bar_count(1) == 1
    assert train_bar_count(0) == 1


def test_screen_and_studies_never_see_out_of_sample_bars(monkeypatch: pytest.MonkeyPatch) -> None:
    candles = _candles()
    first_unseen = candles[train_bar_count(len(candles))].ts_utc
    seen: list[Any] = []
    real = study_module.run_backtest

    def spy(spec: Any, window: Any, **kwargs: Any) -> Any:
        seen.append((window[0].ts_utc, window[-1].ts_utc, len(window)))
        return real(spec, window, **kwargs)

    monkeypatch.setattr(study_module, "run_backtest", spy)
    bench = BacktestBench(candle_loader=lambda _i, _t: candles, monte_carlo_runs=20)
    spec = random_spec(random.Random(5), ("XAUUSD",), (5,))
    assert spec is not None
    bench.screen(spec)
    screened = list(seen)
    bench._backtest(spec)

    assert screened and all(last < first_unseen for _first, last, _n in seen)
    # fit and check together are exactly the in-sample slice; the study backtest is the same bars
    assert sum(count for _first, _last, count in screened) == train_bar_count(len(candles))
    assert seen[-1][2] == train_bar_count(len(candles))


def test_forgotten_strategies_stay_counted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(memory_module, "MAX_TESTED", 3)
    memory = DiscoveryMemory(tmp_path / "memory.json")
    for number in range(5):
        memory.remember_test(
            f"hash{number}",
            name="n",
            verdict="rejected",
            reason="r",
            oos_pf=1.0,
            trades=1,
            spec={},
        )
    memory.save()
    assert len(memory.data["tested"]) == 3
    assert memory.data["forgotten_trials"] == 2
    memory.save()
    assert DiscoveryMemory(tmp_path / "memory.json").data["forgotten_trials"] == 2
