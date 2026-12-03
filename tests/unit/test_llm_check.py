"""The live provider check reports a status per model and never prints secrets."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any

from trader.agents.llm import LLMClient, LLMError, ProviderReply, RateLimited
from trader.agents.llm.check import _NoLedger, check_tiers, extra_tier, format_results

GOOD = ProviderReply('{"summary":"cross","steps":["a","b","c"]}', 20, 30)


class Scripted:
    def __init__(self, item: ProviderReply | Exception) -> None:
        self.item = item
        self.calls = 0

    async def complete(self, **_: Any) -> ProviderReply:
        self.calls += 1
        if isinstance(self.item, Exception):
            raise self.item
        return self.item


def tier(provider: str, model: str, *, free: bool = True) -> dict[str, Any]:
    value: dict[str, Any] = {
        "provider": provider,
        "model": model,
        "max_input_tokens": 1000,
        "max_output_tokens": 50,
    }
    if free:
        value["free"] = True
    else:
        value["input_usd_per_million"] = 1
        value["output_usd_per_million"] = 5
    return value


def client(providers: dict[str, Any]) -> LLMClient:
    config = {
        "tiers": {
            "a": tier("gemini", "g1"),
            "a2": tier("gemini", "g1"),  # same model again: checked once
            "b": tier("groq", "q1"),
            "c": tier("openrouter", "o1"),
            "d": tier("anthropic", "c1", free=False),
        },
        "roles": {"r": "a"},
        "fallback": {},
        "health_probe": {
            "interval_minutes": 15,
            "timeout_seconds": 1,
            "failures_to_open": 3,
            "cooldown_minutes": 10,
        },
    }
    return LLMClient(config=config, providers=providers, ledger=_NoLedger())


def run(providers: dict[str, Any], **kwargs: Any) -> list[Any]:
    return asyncio.run(check_tiers(client(providers), pause_seconds=0, **kwargs))


def test_each_free_model_is_called_once_and_paid_ones_are_skipped() -> None:
    gemini, groq, claude = Scripted(GOOD), Scripted(GOOD), Scripted(GOOD)
    results = run({"gemini": gemini, "groq": groq, "anthropic": claude})
    assert [(r.provider, r.status) for r in results] == [
        ("gemini", "ok"),
        ("groq", "ok"),
        ("openrouter", "no_key"),
    ]
    assert (gemini.calls, groq.calls, claude.calls) == (1, 1, 0)
    assert results[0].input_tokens == 20 and results[0].output_tokens == 30


def test_paid_models_are_called_only_when_asked() -> None:
    claude = Scripted(GOOD)
    results = run({"anthropic": claude}, include_paid=True)
    assert [r.status for r in results] == ["no_key", "no_key", "no_key", "ok"]
    assert claude.calls == 1


def test_failures_are_named_without_replies_or_keys() -> None:
    providers = {
        "gemini": Scripted(RateLimited(42.0)),
        "groq": Scripted(ProviderReply("not json", 5, 5)),
        "openrouter": Scripted(LLMError("model endpoint returned HTTP 404")),
    }
    results = run(providers)
    assert [r.status for r in results] == ["rate_limited", "invalid_output", "error"]
    assert results[0].detail == "retry after 42s"
    assert "404" in results[2].detail
    text = format_results(results)
    assert "not json" not in text
    assert "0 of 3 models answered correctly" in text


def test_a_clean_run_counts_every_model() -> None:
    providers = {name: Scripted(GOOD) for name in ("gemini", "groq", "openrouter")}
    text = format_results(run(providers))
    assert text.endswith("3 of 3 models answered correctly")


def test_the_no_op_ledger_reserves_nothing() -> None:
    ledger = _NoLedger()
    assert ledger.reserve(role="r", model="m", maximum_cost=Decimal(0)) == "check"
    assert ledger.settle("check", cost_usd=Decimal(0)) is None


def test_a_model_name_can_be_tested_before_it_is_configured() -> None:
    gemini = Scripted(GOOD)
    results = run({"gemini": gemini}, extra=[extra_tier("gemini:brand-new-model")])
    assert [r.model for r in results if r.status == "ok"] == ["g1", "brand-new-model"]
    assert gemini.calls == 2


def test_an_extra_model_needs_a_provider_and_a_name() -> None:
    import pytest

    for bad in ("", "gemini", ":model", "gemini:"):
        with pytest.raises(ValueError):
            extra_tier(bad)
