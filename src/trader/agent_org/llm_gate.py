"""Internal client for the isolated ai-gates service.

The agent container receives no provider credentials and uses this client only
for read-only, background analysis.  A missing or unavailable gate is a safe
fallback: deterministic worker output remains authoritative.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx


class LLMGateError(RuntimeError):
    """The internal LLM gate could not return a bounded response."""


class HttpLLMGateClient:
    """Call the internal gate without exposing provider keys to ai-agents."""

    def __init__(self, base_url: str, *, timeout_seconds: float = 5.0) -> None:
        if not base_url or not base_url.startswith(("http://", "https://")):
            raise ValueError("LLM_GATE_URL must be an HTTP(S) URL")
        if timeout_seconds <= 0:
            raise ValueError("LLM gate timeout must be positive")
        self._url = base_url.rstrip("/") + "/v1/complete"
        self._timeout = timeout_seconds

    async def complete(
        self,
        *,
        agent: str,
        operation: str,
        payload: Mapping[str, Any],
        corr_id: str,
        account: str | None = None,
        cycle_id: str | None = None,
    ) -> Mapping[str, Any]:
        request = {
            "agent": agent,
            "operation": operation,
            "payload": dict(payload),
            "corr_id": corr_id,
            "account": account,
            "cycle_id": cycle_id,
        }
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, trust_env=False, follow_redirects=False
            ) as client:
                response = await client.post(self._url, json=request)
        except httpx.RequestError as exc:
            raise LLMGateError("internal LLM gate request failed") from exc
        if response.status_code != 200:
            raise LLMGateError("internal LLM gate returned a non-success status")
        try:
            body = response.json()
        except ValueError as exc:
            raise LLMGateError("internal LLM gate returned invalid JSON") from exc
        if not isinstance(body, Mapping) or not isinstance(body.get("result"), Mapping):
            raise LLMGateError("internal LLM gate returned an invalid result")
        return dict(body["result"])


def build_llm_gate_from_environment() -> HttpLLMGateClient | None:
    """Build the client only when the internal URL is explicitly configured."""

    import os

    url = os.getenv("LLM_GATE_URL", "").strip()
    if not url:
        return None
    return HttpLLMGateClient(url, timeout_seconds=float(os.getenv("LLM_GATE_TIMEOUT", "5")))
