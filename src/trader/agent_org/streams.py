"""Redis Streams transport for the agent-organization supervisor.

This adapter keeps transport concerns outside the supervisor and hot path. One
adapter owns one worker inbox; it serializes validated envelopes, reads urgent
messages before normal ones, acknowledges only after successful dispatch, and
dead-letters a message after bounded failures.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Protocol

from .interfaces import MessageEnvelope, StreamNames
from .supervisor import AgentSupervisor

StreamRow = tuple[str | bytes, list[tuple[str | bytes, Mapping[str | bytes, Any]]]]


class AsyncStreamClient(Protocol):
    """Small subset of redis.asyncio client used by the adapter."""

    async def xadd(
        self, name: str, fields: Mapping[str, str], **kwargs: Any
    ) -> str | bytes: ...

    async def xreadgroup(
        self,
        groupname: str,
        consumername: str,
        streams: Mapping[str, str],
        **kwargs: Any,
    ) -> list[StreamRow] | None: ...

    async def xack(self, name: str, groupname: str, *ids: str) -> int: ...

    async def xgroup_create(
        self,
        name: str,
        groupname: str,
        id: str = "0",
        mkstream: bool = False,
    ) -> Any: ...


def _text(value: str | bytes) -> str:
    return value.decode() if isinstance(value, bytes) else value


class RedisStreamsAdapter:
    """Connect one supervisor to its two Redis Streams inboxes."""

    def __init__(
        self,
        client: AsyncStreamClient,
        supervisor: AgentSupervisor,
        *,
        group: str = "agent-workers",
        consumer: str = "worker-1",
        block_ms: int = 200,
        maxlen: int = 100_000,
        max_failures: int = 3,
    ) -> None:
        if not group or not consumer:
            raise ValueError("group and consumer are required")
        if block_ms < 0 or maxlen < 1 or max_failures < 1:
            raise ValueError("invalid stream adapter bounds")
        self.client = client
        self.supervisor = supervisor
        self.group = group
        self.consumer = consumer
        self.block_ms = block_ms
        self.maxlen = maxlen
        self.max_failures = max_failures
        self._group_ready = False
        self._failures: dict[tuple[str, str], int] = {}

    @property
    def streams(self) -> tuple[str, str]:
        return (
            StreamNames.inbox(self.supervisor.agent.name, "urgent"),
            StreamNames.inbox(self.supervisor.agent.name, "normal"),
        )

    async def ensure_group(self) -> None:
        """Create the consumer group for both inbox streams, idempotently."""
        if self._group_ready:
            return
        for stream in self.streams:
            try:
                await self.client.xgroup_create(
                    stream, self.group, id="0", mkstream=True
                )
            except Exception as exc:  # noqa: BLE001 - Redis BUSYGROUP is expected
                if "BUSYGROUP" not in str(exc).upper():
                    raise
        self._group_ready = True

    def _validate_route(self, message: MessageEnvelope) -> None:
        if message.to != self.supervisor.agent.name:
            raise PermissionError("message recipient does not match worker inbox")
        if message.to == "chief":
            if message.from_agent == "chief":
                raise PermissionError("chief cannot route to its own inbox")
        elif message.from_agent != "chief":
            raise PermissionError("worker-to-worker route rejected")

    async def publish(self, message: MessageEnvelope) -> str:
        """Publish one validated envelope to this worker's priority inbox."""
        self._validate_route(message)
        stream = StreamNames.inbox(message.to, message.priority)
        encoded = message.model_dump_json(by_alias=True, exclude_none=True)
        result = await self.client.xadd(
            stream,
            {"message": encoded, "msg_id": message.msg_id},
            maxlen=self.maxlen,
            approximate=True,
        )
        return _text(result)

    @staticmethod
    def _decode_message(
        fields: Mapping[str | bytes, Any],
    ) -> MessageEnvelope:
        raw = fields.get("message", fields.get(b"message"))
        if raw is None:
            raise ValueError("stream message field is missing")
        return MessageEnvelope.model_validate_json(_text(raw))

    async def _dead_letter(
        self,
        stream: str,
        message_id: str,
        fields: Mapping[str | bytes, Any],
        *,
        error: str,
        attempts: int,
    ) -> None:
        raw = fields.get("message", fields.get(b"message", ""))
        self._failures.pop((stream, message_id), None)
        await self.client.xadd(
            f"{stream}:dead",
            {
                "message": _text(raw) if isinstance(raw, (str, bytes)) else str(raw),
                "message_id": message_id,
                "error": error[:500],
                "attempts": str(attempts),
            },
            maxlen=self.maxlen,
            approximate=True,
        )
        await self.client.xack(stream, self.group, message_id)

    async def _consume_stream(self, stream: str, block_ms: int) -> int:
        rows = await self.client.xreadgroup(
            self.group,
            self.consumer,
            {stream: ">"},
            count=1,
            block=block_ms,
        )
        processed = 0
        for returned_stream, messages in rows or []:
            actual_stream = _text(returned_stream)
            for returned_id, fields in messages:
                message_id = _text(returned_id)
                try:
                    envelope = self._decode_message(fields)
                    await self.supervisor.dispatch(actual_stream, envelope)
                except Exception as exc:  # noqa: BLE001 - bounded worker failure
                    key = (actual_stream, message_id)
                    attempts = self._failures.get(key, 0) + 1
                    if attempts >= self.max_failures:
                        await self._dead_letter(
                            actual_stream,
                            message_id,
                            fields,
                            error=type(exc).__name__,
                            attempts=attempts,
                        )
                    else:
                        self._failures[key] = attempts
                    continue
                await self.client.xack(actual_stream, self.group, message_id)
                self._failures.pop((actual_stream, message_id), None)
                processed += 1
        return processed

    async def consume_once(self) -> int:
        """Read urgent first, then normal, dispatching at most one per stream."""
        await self.ensure_group()
        urgent, normal = self.streams
        processed = await self._consume_stream(urgent, self.block_ms)
        if processed:
            return processed
        return await self._consume_stream(normal, self.block_ms)
