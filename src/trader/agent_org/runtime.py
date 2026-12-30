"""Shadow-only runtime for the agent-organization supervisor.

This process deliberately has no broker credentials, broker adapter, order
writer, or risk/configuration access.  It proves the supervisor/worker/stream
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
from pathlib import Path
from typing import Any

from .gates import ReadOnlyGateClient
from .interfaces import MessageEnvelope
from .streams import RedisStreamsAdapter
from .supervisor import AgentSupervisor
from .workers import MarketDataAnalystWorker

LOGGER = logging.getLogger(__name__)
HEARTBEAT_NAME = "agent_org_heartbeat.json"


async def _shadow_provider(operation: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return a deterministic shadow result without making a network call.

    The API Gate is intentionally not bundled into this container.  Keeping a
    provider stub here lets the worker and stream contracts be exercised while
    making it impossible for the shadow service to reach a broker or external
    API by accident.
    """

    del payload
    return {"status": "shadow_gate_unavailable", "operation": operation}


async def _heartbeat(
    path: Path,
    stop: asyncio.Event,
    interval: float,
    *,
    stream_status: Callable[[], dict[str, Any]] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    while not stop.is_set():
        payload = {
            "service": "ai-agents",
            "mode": "shadow",
            "status": "healthy",
            "pid": os.getpid(),
            "timestamp": time.time(),
            "broker_access": False,
            "order_writer": False,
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
    worker = MarketDataAnalystWorker(gate)
    supervisor = AgentSupervisor(worker)

    async def handle(message: MessageEnvelope) -> dict[str, Any]:
        return dict(await worker.handle(message))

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
    stream_state: dict[str, Any] = {"status": "disabled", "processed": 0}

    adapter: RedisStreamsAdapter | None = None
    redis_client: Any | None = None
    if os.getenv("AGENT_STREAMS_ENABLED", "true").lower() in {"1", "true", "yes"}:
        try:
            import redis.asyncio as redis

            redis_client = redis.from_url(  # type: ignore[no-untyped-call]
                os.getenv("REDIS_URL", "redis://redis:6379/0")
            )
            adapter = RedisStreamsAdapter(
                redis_client,
                supervisor,
                group=os.getenv("AGENT_STREAM_GROUP", "agent-workers"),
                consumer=os.getenv("AGENT_STREAM_CONSUMER", f"market-data-{os.getpid()}"),
                block_ms=int(os.getenv("AGENT_STREAM_BLOCK_MS", "200")),
            )
            await adapter.ensure_group()
            stream_state["status"] = "connected"
        except Exception:  # noqa: BLE001 - shadow service fails closed
            LOGGER.exception("agent shadow streams unavailable; heartbeat continues")
            stream_state["status"] = "unavailable"

    async def consume() -> None:
        while not stop.is_set():
            if adapter is not None:
                try:
                    stream_state["processed"] += await adapter.consume_once()
                    stream_state["status"] = "connected"
                except Exception:  # noqa: BLE001 - transport is non-critical
                    LOGGER.exception("agent shadow stream consume failed")
                    stream_state["status"] = "unavailable"
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
            except TimeoutError:
                continue

    LOGGER.info("ai-agents shadow supervisor started heartbeat=%s", heartbeat)
    heartbeat_task = asyncio.create_task(
        _heartbeat(heartbeat, stop, interval, stream_status=lambda: dict(stream_state))
    )
    consume_task = asyncio.create_task(consume())
    await stop.wait()
    await asyncio.gather(heartbeat_task, consume_task)
    await supervisor.stop()
    if redis_client is not None:
        await redis_client.aclose()


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    asyncio.run(run())


if __name__ == "__main__":
    main()
