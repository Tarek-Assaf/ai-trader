"""Bounded API Gate wrapper with read-only failover.

Providers are injected by deployment code; this module never owns credentials
and never accepts broker-write-shaped operations. Each provider has a bounded
concurrency semaphore and timeout, and failover is explicit and observable.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

from .gates import GateRequestError, GateResult, ProviderCall, ReadOnlyGateClient


class ApiGate:
    def __init__(
        self,
        providers: Mapping[str, ProviderCall],
        *,
        allowed_operations: Mapping[str, frozenset[str]] | None = None,
        timeout_seconds: float = 5.0,
        max_concurrency: int = 4,
    ) -> None:
        if timeout_seconds <= 0 or max_concurrency < 1:
            raise ValueError("invalid API Gate bounds")
        self.client = ReadOnlyGateClient(providers, allowed_operations=allowed_operations)
        self.timeout_seconds = timeout_seconds
        self._semaphores = {name: asyncio.Semaphore(max_concurrency) for name in providers}

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> GateResult:
        semaphore = self._semaphores.get(provider.strip())
        if semaphore is None:
            # Let the existing client produce the safe unknown-provider error.
            return await self.client.request_with_provenance(provider, operation, payload)
        try:
            async with semaphore:
                result = await asyncio.wait_for(
                    self.client.request_with_provenance(provider, operation, payload),
                    timeout=self.timeout_seconds,
                )
        except TimeoutError as exc:
            raise GateRequestError("provider request timed out") from exc
        return result

    async def request_with_failover(
        self,
        providers: tuple[str, ...],
        operation: str,
        payload: Mapping[str, Any],
    ) -> GateResult:
        if not providers:
            raise GateRequestError("no API providers configured")
        last_error: GateRequestError | None = None
        for provider in providers:
            try:
                return await self.request(provider, operation, payload)
            except GateRequestError as exc:
                last_error = exc
        raise GateRequestError("all API providers failed") from last_error
