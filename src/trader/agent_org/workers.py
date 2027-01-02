"""Agent workers built on the transport-neutral organization interfaces.

Workers receive structured envelopes from the supervisor and use injected
read-only gates for external data.  They never receive broker credentials and
cannot send broker writes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from .interfaces import AgentBase, GateClient, LLMGateClient, MessageEnvelope, ToolAllowList


class MarketDataAnalystWorker(AgentBase):
    """Fetch one allow-listed market-data request through the API Gate.

    The worker is intentionally deterministic: it validates the envelope and
    delegates the provider/operation allow-list and secret handling to the
    injected ``GateClient``.  It accepts only Chief tasks and never touches a
    broker adapter or an order path.
    """

    name = "market_data"
    tools = ToolAllowList(read=("api_gate.read",))

    def __init__(self, gate: GateClient) -> None:
        self._gate = gate

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("market-data tasks must come from chief")
        if message.kind != "task":
            raise ValueError("market-data worker accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("market-data task deadline has passed")

        payload = message.payload
        provider = payload.get("provider")
        operation = payload.get("operation")
        request = payload.get("request", {})
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError("market-data provider is required")
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("market-data operation is required")
        if not isinstance(request, Mapping):
            raise ValueError("market-data request must be a mapping")

        data = await self._gate.request(provider, operation, request)
        return {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "provider": provider.strip(),
            "operation": operation.strip(),
            "data": dict(data),
        }


class PerformanceAnalystWorker(AgentBase):
    """Build a deterministic, read-only explanation package for one trade.

    The performance worker never writes a position, changes an SI, or grades a
    strategy.  It accepts only Chief tasks and can either consume redacted
    journal/bar/news fixtures in the envelope or fetch them through the
    injected read-only gate.  Any missing causal field is reported as
    ``unknown`` rather than guessed.
    """

    name = "performance"
    tools = ToolAllowList(
        read=("journal.read", "bars.read", "news.read"),
    )

    def __init__(self, gate: GateClient, llm_gate: LLMGateClient | None = None) -> None:
        self._gate = gate
        self._llm_gate = llm_gate
        self._results: dict[str, Mapping[str, Any]] = {}

    async def handle(self, message: MessageEnvelope) -> Mapping[str, Any]:
        if message.to != self.name:
            raise PermissionError("message recipient does not match worker")
        if message.from_agent != "chief":
            raise PermissionError("performance tasks must come from chief")
        if message.kind != "task":
            raise ValueError("performance worker accepts task messages only")
        if message.deadline < datetime.now(UTC):
            raise TimeoutError("performance task deadline has passed")
        if message.msg_id in self._results:
            return self._results[message.msg_id]

        trade_id = message.payload.get("trade_id")
        if not isinstance(trade_id, str) or not trade_id.strip():
            raise ValueError("trade_id is required")

        journal = await self._read_mapping(
            message.payload.get("journal"),
            "journal",
            "read_trade",
            {"trade_id": trade_id},
        )
        bars = await self._read_sequence(
            message.payload.get("bars"),
            "bars",
            "read_trade_window",
            {"trade_id": trade_id},
        )
        news = await self._read_sequence(
            message.payload.get("news"),
            "news",
            "read_window",
            {"trade_id": trade_id},
            required=False,
        )

        side = journal.get("side")
        entry = journal.get("entry_price")
        exit_price = journal.get("exit_price")
        if side not in {"buy", "sell"}:
            raise ValueError("journal side must be buy or sell")
        if not isinstance(entry, int | float) or not isinstance(exit_price, int | float):
            raise ValueError("journal entry_price and exit_price are required")

        highs = [
            bar["high"]
            for bar in bars
            if isinstance(bar, Mapping) and isinstance(bar.get("high"), int | float)
        ]
        lows = [
            bar["low"]
            for bar in bars
            if isinstance(bar, Mapping) and isinstance(bar.get("low"), int | float)
        ]
        if side == "buy":
            mfe = max(highs, default=entry) - entry
            mae = min(lows, default=entry) - entry
            points = exit_price - entry
        else:
            mfe = entry - min(lows, default=entry)
            mae = entry - max(highs, default=entry)
            points = entry - exit_price
        outcome = "win" if points > 0 else "loss" if points < 0 else "flat"
        result: Mapping[str, Any] = {
            "msg_id": message.msg_id,
            "task_id": message.task_id,
            "trade_id": trade_id.strip(),
            "outcome": outcome,
            "points": points,
            "mfe_points": mfe,
            "mae_points": mae,
            "close_reason": journal.get("close_reason", "unknown"),
            "bars_seen": len(bars),
            "news_items_seen": len(news),
            "evidence_ids": list(message.evidence_ids),
        }
        if self._llm_gate is not None:
            try:
                result = {
                    **result,
                    "llm_lesson": await self._llm_gate.complete(
                        agent="performance",
                        operation="trade_lesson",
                        payload=result,
                        corr_id=message.msg_id,
                        cycle_id=message.task_id,
                    ),
                }
            except Exception:  # noqa: BLE001 - deterministic result remains authoritative
                pass
        self._results[message.msg_id] = result
        return result

    async def _read_mapping(
        self,
        value: Any,
        provider: str,
        operation: str,
        request: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        if value is None:
            value = await self._gate.request(provider, operation, request)
        if not isinstance(value, Mapping):
            raise ValueError(f"{provider} data must be a mapping")
        return value

    async def _read_sequence(
        self,
        value: Any,
        provider: str,
        operation: str,
        request: Mapping[str, Any],
        *,
        required: bool = True,
    ) -> Sequence[Mapping[str, Any]]:
        if value is None and not required:
            return ()
        if value is None:
            value = await self._gate.request(provider, operation, request)
        if isinstance(value, Mapping):
            value = value.get("bars" if provider == "bars" else "items", ())
        if not isinstance(value, Sequence) or isinstance(value, str | bytes):
            raise ValueError(f"{provider} data must be a sequence")
        return tuple(item for item in value if isinstance(item, Mapping))
