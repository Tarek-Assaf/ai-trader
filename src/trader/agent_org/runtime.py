"""Shadow-only runtime for the agent-organization supervisor.

This process deliberately has no broker credentials, broker adapter, order
writer, or risk/configuration access. It proves the supervisor/worker/stream
heartbeat in a separate container while the trading container remains the only
hot-path and broker-writing process.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .auditor import AuditorWorker
from .chief import ChiefPlanner
from .collector import CollectorWorker
from .data_steward import DataStewardWorker
from .gates import ReadOnlyGateClient
from .interfaces import AgentBase, GateClient, MessageEnvelope
from .llm_gate import build_llm_gate_from_environment
from .ops import OpsWorker
from .research import ResearchWorker
from .streams import RedisStreamsAdapter
from .supervisor import AgentSupervisor
from .trade_manager_shadow import TradeManagerShadowWorker
from .tuner import TunerWorker
from .workers import MarketDataAnalystWorker, PerformanceAnalystWorker

LOGGER = logging.getLogger(__name__)
HEARTBEAT_NAME = "agent_org_heartbeat.json"


async def _shadow_provider(operation: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return a deterministic shadow result without making a network call."""
    del payload
    return {"status": "shadow_gate_unavailable", "operation": operation}


def build_shadow_workers(
    gate: GateClient, llm_gate: Any | None = None
) -> dict[str, AgentBase]:
    """Build every non-writing worker behind the shared read-only gate.

    Executor is intentionally absent: broker writes remain isolated from the
    ai-agents container. Each worker owns its own supervisor and Redis inbox.
    """
    workers: dict[str, AgentBase] = {
        "market_data": MarketDataAnalystWorker(gate),
        "performance": PerformanceAnalystWorker(gate, llm_gate),
        "auditor": AuditorWorker(llm_gate),
        "collector": CollectorWorker(gate),
        "data_steward": DataStewardWorker(gate),
        "ops": OpsWorker(gate),
        "research": ResearchWorker(gate, llm_gate),
        "tuner": TunerWorker(),
        "trade_manager": TradeManagerShadowWorker(),
    }
    if set(workers) != {
        "market_data",
        "performance",
        "auditor",
        "collector",
        "data_steward",
        "ops",
        "research",
        "tuner",
        "trade_manager",
    }:
        raise RuntimeError("shadow worker registry is incomplete")
    return workers


@dataclass(frozen=True)
class ShadowOrganization:
    """Chief plus non-writing workers for the isolated shadow runtime."""

    chief: ChiefPlanner
    workers: dict[str, AgentBase]


def build_shadow_organization(
    gate: GateClient, *, max_pending: int = 256, llm_gate: Any | None = None
) -> ShadowOrganization:
    """Wire the Chief planner to the read-only worker registry.

    The Chief only creates validated envelopes; it cannot publish broker writes.
    """
    return ShadowOrganization(
        chief=ChiefPlanner(max_pending=max_pending),
        workers=build_shadow_workers(gate, llm_gate),
    )


async def _heartbeat(
    path: Path,
    stop: asyncio.Event,
    interval: float,
    *,
    stream_status: Callable[[], dict[str, Any]] | None = None,
    worker_names: tuple[str, ...] = (),
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    while not stop.is_set():
        payload: dict[str, Any] = {
            "service": "ai-agents",
            "mode": "shadow",
            "status": "healthy",
            "pid": os.getpid(),
            "timestamp": time.time(),
            "broker_access": False,
            "order_writer": False,
            "workers": list(worker_names),
        }
        if stream_status is not None:
            payload["stream_status"] = stream_status()
        path.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except TimeoutError:
            continue


async def run() -> None:
    interval = float(os.getenv("AGENT_HEARTBEAT_SECONDS", "10"))
    if interval <= 0:
        raise ValueError("AGENT_HEARTBEAT_SECONDS must be positive")

    gate = ReadOnlyGateClient(
        {"shadow": _shadow_provider},
        allowed_operations={"shadow": frozenset({"market_data"})},
    )
    organization = build_shadow_organization(gate, llm_gate=build_llm_gate_from_environment())
    workers = organization.workers
    supervisors = {name: AgentSupervisor(worker) for name, worker in workers.items()}
    for name, supervisor in supervisors.items():
        worker = workers[name]

        async def handle(
            message: MessageEnvelope, *, _worker: AgentBase = worker
        ) -> dict[str, Any]:
            return dict(await _worker.handle(message))

        supervisor.register(handle)
        supervisor.start()

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for name in ("SIGTERM", "SIGINT"):
        sig = getattr(signal, name, None)
        if sig is not None:
            loop.add_signal_handler(sig, stop.set)

    workspace = Path(os.getenv("WORKSPACE_ROOT", "/workspace"))
    heartbeat = workspace / "state" / "agent_org" / HEARTBEAT_NAME
    stream_state: dict[str, Any] = {
        "status": "disabled",
        "processed": 0,
        "workers": list(workers),
        "chief_pending": len(organization.chief.pending()),
    }

    adapters: dict[str, RedisStreamsAdapter] = {}
    redis_client: Any | None = None
    if os.getenv("AGENT_STREAMS_ENABLED", "true").lower() in {"1", "true", "yes"}:
        try:
            import redis.asyncio as redis

            redis_client = redis.from_url(  # type: ignore[no-untyped-call]
                os.getenv("REDIS_URL", "redis://redis:6379/0")
            )
            group = os.getenv("AGENT_STREAM_GROUP", "agent-workers")
            consumer_base = os.getenv("AGENT_STREAM_CONSUMER", f"shadow-{os.getpid()}")
            block_ms = int(os.getenv("AGENT_STREAM_BLOCK_MS", "200"))
            for name, supervisor in supervisors.items():
                adapter = RedisStreamsAdapter(
                    redis_client,
                    supervisor,
                    group=group,
                    consumer=f"{consumer_base}-{name}",
                    block_ms=block_ms,
                )
                await adapter.ensure_group()
                adapters[name] = adapter
            stream_state["status"] = "connected"
        except Exception:  # noqa: BLE001 - shadow service fails closed
            LOGGER.exception("agent shadow streams unavailable; heartbeat continues")
            adapters.clear()
            stream_state["status"] = "unavailable"

    async def consume() -> None:
        while not stop.is_set():
            if adapters:
                results = await asyncio.gather(
                    *(adapter.consume_once() for adapter in adapters.values()),
                    return_exceptions=True,
                )
                failures = [result for result in results if isinstance(result, Exception)]
                if failures:
                    LOGGER.error("agent shadow stream consume failures=%d", len(failures))
                    stream_state["status"] = "unavailable"
                else:
                    stream_state["status"] = "connected"
                    stream_state["processed"] += sum(
                        result for result in results if isinstance(result, int)
                    )
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
            except TimeoutError:
                continue

    LOGGER.info(
        "ai-agents shadow supervisor started heartbeat=%s workers=%s",
        heartbeat,
        ",".join(workers),
    )
    heartbeat_task = asyncio.create_task(
        _heartbeat(
            heartbeat,
            stop,
            interval,
            stream_status=lambda: dict(stream_state),
            worker_names=tuple(workers),
        )
    )
    consume_task = asyncio.create_task(consume())
    await stop.wait()
    await asyncio.gather(heartbeat_task, consume_task)
    for supervisor in supervisors.values():
        await supervisor.stop()
    if redis_client is not None:
        await redis_client.aclose()


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    asyncio.run(run())


if __name__ == "__main__":
    main()
