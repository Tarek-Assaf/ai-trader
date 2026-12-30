"""Read-only API gate primitives for agent workers.

The gate is deliberately transport-neutral: deployment code supplies provider
callables, while agents receive only validated mappings. No broker write
operation is accepted here; the Executor remains the only broker writer.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

ProviderCall = Callable[[str, Mapping[str, Any]], Awaitable[Mapping[str, Any]]]

_WRITE_MARKERS = frozenset(
    {"write", "order", "trade", "execute", "close", "cancel", "modify", "delete", "mutate"}
)


class GateRequestError(RuntimeError):
    """A provider response could not be returned as structured read-only data."""


class GatePermissionError(PermissionError):
    """The requested operation is outside the read-only gate boundary."""


@dataclass(frozen=True)
class GateResult:
    """Provider data returned to an agent, with its provenance preserved."""

    provider: str
    operation: str
    data: Mapping[str, Any]


class ReadOnlyGateClient:
    """Invoke allow-listed provider reads without exposing provider credentials."""

    def __init__(
        self,
        providers: Mapping[str, ProviderCall],
        *,
        allowed_operations: Mapping[str, frozenset[str]] | None = None,
    ) -> None:
        self._providers = dict(providers)
        self._allowed_operations = dict(allowed_operations or {})

    def _check_operation(self, provider: str, operation: str) -> str:
        provider_name = provider.strip()
        operation_name = operation.strip()
        if not provider_name or not operation_name:
            raise GatePermissionError("provider and operation are required")
        if provider_name not in self._providers:
            raise GateRequestError("unknown provider")
        lowered = operation_name.lower().replace("-", "_")
        if any(marker in lowered.split("_") for marker in _WRITE_MARKERS):
            raise GatePermissionError("API Gate permits read-only operations")
        allowed = self._allowed_operations.get(provider_name)
        if allowed is not None and operation_name not in allowed:
            raise GatePermissionError("operation is not allow-listed for provider")
        return operation_name

    async def request(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        """Return provider data or raise a bounded, secret-free gate error."""

        operation_name = self._check_operation(provider, operation)
        try:
            result = await self._providers[provider.strip()](operation_name, payload)
        except GatePermissionError:
            raise
        except Exception as exc:  # noqa: BLE001 - provider details stay private
            raise GateRequestError("provider request failed") from exc
        if not isinstance(result, Mapping):
            raise GateRequestError("provider returned a non-mapping response")
        return result

    async def request_with_provenance(
        self, provider: str, operation: str, payload: Mapping[str, Any]
    ) -> GateResult:
        """Return structured read-only data and its provider/operation labels."""

        operation_name = self._check_operation(provider, operation)
        return GateResult(
            provider=provider.strip(),
            operation=operation_name,
            data=await self.request(provider, operation_name, payload),
        )
