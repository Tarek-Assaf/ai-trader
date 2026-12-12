"""Run the strategy discovery agent on a schedule inside the container.

It reads the public internet and the recorded market data, writes reports under
``/workspace/state/discovery`` and sends the owner one Telegram summary per cycle.  It never
touches a broker, an order path or a risk/gate file.
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
import threading
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from trader.core.logging import configure_logging
from trader.core.settings import EnvironmentSettings
from trader.discovery.mission import MissionBoard, state_dir

_LOG = logging.getLogger(__name__)
STATE_DIR = state_dir()
DEFAULT_INTERVAL_MINUTES = 15
RETRY_AFTER_FAILURE_MINUTES = 30
FIRST_RUN_DELAY_SECONDS = 300  # let the API and the recorder finish starting
MODEL_TIMEOUT_SECONDS = 180  # a long typed reply takes far longer than a chat answer


def _enabled() -> bool:
    return os.environ.get("DISCOVERY_AGENT_ENABLED", "true").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _interval_seconds() -> float:
    try:
        minutes = float(os.environ.get("DISCOVERY_INTERVAL_MINUTES", DEFAULT_INTERVAL_MINUTES))
    except ValueError:
        minutes = DEFAULT_INTERVAL_MINUTES
    return max(5.0, minutes) * 60.0


def _telegram_notifier(settings: EnvironmentSettings) -> Any:
    bot_setting = settings.telegram_bot_token
    bot = bot_setting.get_secret_value() if bot_setting else ""
    chat = (settings.telegram_owner_chat_ids or "").split(",")[0].strip()
    if not bot or not chat:
        return None

    def send(message: str) -> None:
        body = urllib.parse.urlencode({"chat_id": chat, "text": message[:3500]}).encode()
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{bot}/sendMessage", data=body, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=10):  # noqa: S310 - fixed https host
                return
        except (OSError, ValueError):
            _LOG.warning("discovery summary could not be sent to Telegram")

    return send


def build_bench(lab_config: Path, lake: Path, holdout: Path) -> Any:
    """The backtest bench over the lab's in-sample history (sealed holdout months excluded)."""
    from trader.discovery.agent import DiscoveryConfig
    from trader.discovery.study import BacktestBench
    from trader.lab.runner import (
        holdout_months,
        load_histdata_candles,
        pessimistic_cost_model,
        strategy_lab_max_training_years,
    )

    max_years = strategy_lab_max_training_years(lab_config)

    def candle_loader(instrument: str, timeframe: int) -> Any:
        """Non-holdout candles; the bench keeps only the lab's in-sample part of them."""
        # Exclude every instrument's sealed months: a lab run that tests both does the same,
        # so this history never ends later than the one the lab splits.
        sealed = holdout_months(holdout, DiscoveryConfig().instruments)
        candles = load_histdata_candles(
            lake,
            instrument,
            timeframe,
            exclude_months=sealed,
            cache_root=Path("/workspace/state/lab/cache"),
        )
        if max_years is not None and sealed:
            first = min(sealed)
            cutoff = datetime(first[0] - max_years, first[1], 1, tzinfo=UTC)
            candles = tuple(item for item in candles if item.ts_utc >= cutoff)
        return candles

    bench = BacktestBench(
        candle_loader=candle_loader, cost_model=pessimistic_cost_model(lab_config)
    )
    return bench


def build_market_study(bench: Any, instruments: Any) -> Any:
    """The weekly market study over the in-sample 5-minute history, stored beside the memory."""
    from trader.discovery.market_study import StudyStore, reactions

    def compute() -> list[Any]:
        table: list[Any] = []
        for instrument in instruments:
            table += reactions(
                bench.candles(instrument, 5),
                instrument,
                cost_points=bench.round_trip_cost(instrument),
                # T-330: the full indicator grid stays out of the worker until its
                # runtime and memory are measured.
                include_grid=False,
            )
        return table

    return StudyStore(STATE_DIR / "market_study.json", compute=compute)


def build_agent(settings: EnvironmentSettings) -> Any:
    """Assemble the agent from checked-in configuration; imports are local to keep start fast."""
    from sqlalchemy import create_engine

    from trader.agents.llm.client import LLMClient
    from trader.discovery.agent import DiscoveryAgent, DiscoveryConfig
    from trader.discovery.evaluator import LabEvaluator, prior_trial_ledger
    from trader.discovery.memory import DiscoveryMemory
    from trader.discovery.miner import Miner
    from trader.lab.runner import (
        LabRunner,
        strategy_lab_max_training_years,
    )

    root = Path(__file__).resolve().parents[3]
    llm_config = yaml.safe_load((root / "config" / "llm.yaml").read_text(encoding="utf-8"))
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is required for the model spend ledger")
    engine = create_engine(settings.database_url.get_secret_value())
    llm = LLMClient.from_environment(
        config=llm_config, engine=engine, timeout_seconds=MODEL_TIMEOUT_SECONDS
    )
    lab_config = root / "config" / "strategy_lab.yaml"
    lake = Path(os.environ.get("LAB_LAKE", "/workspace/data/lake"))
    holdout = Path(os.environ.get("LAB_HOLDOUT", "/workspace/data/holdout"))

    memory = DiscoveryMemory(STATE_DIR / "memory.json")
    ledger = prior_trial_ledger(memory.data["tested"])

    def runner_factory(ideas: Any) -> LabRunner:
        return LabRunner(
            ledger=ledger,
            lake_root=lake,
            holdout_root=holdout,
            config_path=lab_config,
            max_training_years=strategy_lab_max_training_years(lab_config),
            lock_path=Path("/workspace/state/lab/run.lock"),
            discovery_ideas=ideas,
            forgotten_trials=int(memory.data["forgotten_trials"]),
        )

    bench = build_bench(lab_config, lake, holdout)
    study = build_market_study(bench, DiscoveryConfig().instruments)
    digger = Miner(bench.screen, instruments=DiscoveryConfig().instruments)

    def mine(rng: Any, skip: Any) -> Any:
        # Preserve provenance: eligible market-study survivors are labelled
        # ``study`` while the miner's existing template search stays ``template``.
        # A failed/stale study simply leaves the normal template search intact.
        try:
            market_study = study.current()
        except Exception:  # noqa: BLE001 - research metadata must not stop a cycle
            market_study = None
        return digger.run_with_metadata(rng, skip, market_study=market_study)

    return DiscoveryAgent(
        miner=mine,
        miner_report=digger.summary,
        market_study=study.current,
        bench=bench,
        llm=llm,
        evaluator=LabEvaluator(
            runner_factory=runner_factory,
            progress_path=STATE_DIR / "lab_progress.json",
            stop_file=STATE_DIR / "stop",
        ),
        memory=memory,
        missions=MissionBoard(STATE_DIR / "mission.json"),
        report_dir=STATE_DIR / "reports",
        notify=_telegram_notifier(settings),
        config=DiscoveryConfig(),
    )


def main() -> int:
    configure_logging()
    stop = threading.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: stop.set())
    if not _enabled():
        _LOG.info("discovery agent disabled (DISCOVERY_AGENT_ENABLED=false)")
        stop.wait()
        return 0
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    stop.wait(FIRST_RUN_DELAY_SECONDS)
    while not stop.is_set():
        wait = _interval_seconds()
        if (STATE_DIR / "stop").exists():
            _LOG.info("discovery stop file present; skipping this cycle")
        else:
            try:
                report = asyncio.run(build_agent(EnvironmentSettings()).run_cycle())
                _LOG.info("discovery cycle done: %s", report.headline())
            except Exception:  # noqa: BLE001 - the loop must survive any single failure
                _LOG.exception("discovery cycle failed")
                wait = RETRY_AFTER_FAILURE_MINUTES * 60.0
        stop.wait(wait)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
