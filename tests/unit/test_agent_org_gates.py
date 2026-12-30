from collections.abc import Mapping
from typing import Any

import pytest

from trader.agent_org.gates import GatePermissionError, GateRequestError, ReadOnlyGateClient


@pytest.mark.asyncio
async def test_gate_returns_structured_provider_data_without_exposing_credentials():
    calls: list[tuple[str, Mapping[str, Any]]] = []

    async def provider(operation: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        calls.append((operation, payload))
        return {"value": 42}

    gate = ReadOnlyGateClient(
        {"prices": provider},
        allowed_operations={"prices": frozenset({"quote"})},
    )
    result = await gate.request_with_provenance("prices", "quote", {"epic": "US100"})

    assert result.provider == "prices"
    assert result.operation == "quote"
    assert result.data == {"value": 42}
    assert calls == [("quote", {"epic": "US100"})]


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["place_order", "trade_close", "delete_quote"])
async def test_gate_rejects_broker_write_shaped_operations(operation: str):
    async def provider(_operation: str, _payload: Mapping[str, Any]) -> Mapping[str, Any]:
        return {}

    gate = ReadOnlyGateClient({"capital": provider})
    with pytest.raises(GatePermissionError):
        await gate.request("capital", operation, {})


@pytest.mark.asyncio
async def test_gate_rejects_unknown_or_unallowlisted_provider():
    async def provider(_operation: str, _payload: Mapping[str, Any]) -> Mapping[str, Any]:
        return {}

    gate = ReadOnlyGateClient(
        {"prices": provider},
        allowed_operations={"prices": frozenset({"quote"})},
    )
    with pytest.raises(GateRequestError):
        await gate.request("unknown", "quote", {})
    with pytest.raises(GatePermissionError):
        await gate.request("prices", "history", {})


@pytest.mark.asyncio
async def test_gate_wraps_provider_failure_without_leaking_details():
    async def provider(_operation: str, _payload: Mapping[str, Any]) -> Mapping[str, Any]:
        raise RuntimeError("secret provider response")

    gate = ReadOnlyGateClient({"prices": provider})
    with pytest.raises(GateRequestError, match="provider request failed") as error:
        await gate.request("prices", "quote", {})
    assert "secret provider response" not in str(error.value)


@pytest.mark.asyncio
async def test_gate_rejects_non_mapping_response():
    async def provider(_operation: str, _payload: Mapping[str, Any]) -> Mapping[str, Any]:
        return "not a mapping"  # type: ignore[return-value]

    gate = ReadOnlyGateClient({"prices": provider})
    with pytest.raises(GateRequestError, match="non-mapping"):
        await gate.request("prices", "quote", {})
