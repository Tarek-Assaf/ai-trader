"""Free-first model chain: zero-cost tiers and rate-limit cooldowns."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from pydantic import BaseModel

from trader.agents.llm import (
    LLMClient,
    LLMError,
    Message,
    ModelUnavailable,
    OpenAICompatibleProvider,
    ProviderReply,
    RateLimited,
)


class Decision(BaseModel):
    action: str


class Ledger:
    """In-memory UsageLedger recording every reservation and settlement."""

    def __init__(self) -> None:
        self.reserved: list[tuple[str, Decimal]] = []
        self.settled: list[tuple[str, Decimal]] = []

    def reserve(self, *, role: str, model: str, maximum_cost: Decimal) -> str:
        self.reserved.append((model, maximum_cost))
        return str(len(self.reserved))

    def settle(self, reservation_id: str, **values: Any) -> None:
        index = int(reservation_id) - 1
        self.settled.append((self.reserved[index][0], values["cost_usd"]))


class Scripted:
    """Provider that replays scripted replies or raises scripted errors (last one repeats)."""

    def __init__(self, *items: ProviderReply | Exception) -> None:
        self.items = list(items)
        self.calls = 0

    async def complete(self, **_: Any) -> ProviderReply:
        self.calls += 1
        item = self.items.pop(0) if len(self.items) > 1 else self.items[0]
        if isinstance(item, Exception):
            raise item
        return item


GOOD = ProviderReply('{"action":"study"}', 10, 5)
BAD = ProviderReply("not json", 10, 5)


def config(*, free_price: bool = False) -> dict[str, Any]:
    free: dict[str, Any] = {"free": True, "max_input_tokens": 1000, "max_output_tokens": 50}
    if free_price:
        free["input_usd_per_million"] = 9
        free["output_usd_per_million"] = 9
    return {
        "tiers": {
            "gem": {"provider": "gemini", "model": "gem-model", **free},
            "groq": {"provider": "groq", "model": "groq-model", **free},
            "claude": {
                "provider": "anthropic",
                "model": "claude-model",
                "max_input_tokens": 1000,
                "max_output_tokens": 50,
                "input_usd_per_million": 2,
                "output_usd_per_million": 10,
            },
        },
        "roles": {"analyst": "gem"},
        "fallback": {"gem": "groq", "groq": "claude"},
        "health_probe": {
            "interval_minutes": 15,
            "timeout_seconds": 1,
            "failures_to_open": 3,
            "cooldown_minutes": 10,
        },
    }


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 2, 6, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


def build(
    providers: dict[str, Any], clock: Clock | None = None, ledger: Ledger | None = None
) -> LLMClient:
    return LLMClient(
        config=config(),
        providers=providers,
        ledger=ledger or Ledger(),
        clock=clock or Clock(),
    )


def ask(client: LLMClient) -> Any:
    messages = (Message(role="user", content="go"),)
    return asyncio.run(client.complete("analyst", messages, Decision))


def test_free_models_cost_nothing_and_ignore_configured_prices() -> None:
    ledger = Ledger()
    client = LLMClient(
        config=config(free_price=True),
        providers={"gemini": Scripted(GOOD)},
        ledger=ledger,
    )
    result = ask(client)
    assert result.model == "gem-model"
    assert result.cost_usd == Decimal(0)
    assert ledger.reserved == [("gem-model", Decimal(0))]


def test_a_paid_model_still_needs_prices() -> None:
    missing = config()
    del missing["tiers"]["claude"]["input_usd_per_million"]
    with pytest.raises(ValueError, match="invalid LLM configuration"):
        LLMClient(config=missing, providers={}, ledger=Ledger())
    zero = config()
    zero["tiers"]["claude"]["input_usd_per_million"] = 0
    with pytest.raises(ValueError, match="invalid model tier"):
        LLMClient(config=zero, providers={}, ledger=Ledger())


def test_a_rate_limited_model_hands_over_to_the_next_one_at_once() -> None:
    gemini = Scripted(RateLimited(None))
    groq = Scripted(GOOD)
    result = ask(build({"gemini": gemini, "groq": groq}))
    assert result.model == "groq-model"
    assert result.fallback_used is True
    assert gemini.calls == 1


def test_the_limited_model_rests_for_the_retry_after_then_returns() -> None:
    clock = Clock()
    gemini = Scripted(RateLimited(30.0), GOOD)
    groq = Scripted(GOOD)
    client = build({"gemini": gemini, "groq": groq}, clock)
    assert ask(client).model == "groq-model"
    assert ask(client).model == "groq-model"  # still resting: gemini is not called again
    assert gemini.calls == 1
    clock.now += timedelta(seconds=31)
    assert ask(client).model == "gem-model"


def test_without_a_retry_after_the_rest_is_a_minute_then_backs_off() -> None:
    clock = Clock()
    gemini = Scripted(RateLimited(None))
    client = build({"gemini": gemini, "groq": Scripted(GOOD)}, clock)
    ask(client)
    clock.now += timedelta(seconds=59)
    ask(client)
    assert gemini.calls == 1
    clock.now += timedelta(seconds=2)
    ask(client)  # a minute has passed: gemini is tried, limited again, and now rests two minutes
    assert gemini.calls == 2
    clock.now += timedelta(seconds=61)
    ask(client)
    assert gemini.calls == 2
    clock.now += timedelta(seconds=60)
    ask(client)
    assert gemini.calls == 3


def test_a_rate_limit_is_not_a_health_failure() -> None:
    clock = Clock()
    gemini = Scripted(RateLimited(1.0))
    client = build({"gemini": gemini, "groq": Scripted(GOOD)}, clock)
    for _ in range(5):
        ask(client)
        clock.now += timedelta(seconds=2)
    assert gemini.calls == 5  # the circuit breaker never opened for a ten minute cooldown


def test_claude_is_the_last_resort_and_only_it_costs_money() -> None:
    ledger = Ledger()
    providers = {
        "gemini": Scripted(RateLimited(None)),
        "groq": Scripted(BAD),
        "anthropic": Scripted(GOOD),
    }
    result = ask(build(providers, ledger=ledger))
    assert result.model == "claude-model"
    assert result.cost_usd > 0
    paid = [model for model, cost in ledger.settled if cost > 0]
    assert paid == ["claude-model"]


def test_paid_fallback_waits_until_all_three_free_models_fail() -> None:
    cfg = config()
    cfg["tiers"]["openrouter"] = {
        "provider": "openrouter",
        "model": "or-model",
        "free": True,
        "max_input_tokens": 1000,
        "max_output_tokens": 50,
    }
    cfg["fallback"] = {"gem": "groq", "groq": "openrouter", "openrouter": "claude"}
    ledger = Ledger()
    providers = {
        "gemini": Scripted(BAD),
        "groq": Scripted(BAD),
        "openrouter": Scripted(BAD),
        "anthropic": Scripted(GOOD),
    }
    client = LLMClient(config=cfg, providers=providers, ledger=ledger, clock=Clock())
    result = asyncio.run(
        client.complete("analyst", (Message(role="user", content="go"),), Decision)
    )
    assert result.model == "claude-model"
    assert [model for model, _cost in ledger.reserved] == [
        "gem-model",
        "groq-model",
        "or-model",
        "claude-model",
    ]


def test_a_provider_without_a_key_is_skipped() -> None:
    result = ask(build({"anthropic": Scripted(GOOD)}))
    assert result.model == "claude-model"


def test_free_tiers_are_never_probed() -> None:
    gemini = Scripted(GOOD)
    client = build({"gemini": gemini, "anthropic": Scripted(GOOD)})
    asyncio.run(client.run_health_probes())
    assert gemini.calls == 0


def test_a_429_reply_becomes_a_rate_limit_with_the_wait_time() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "42"}, json={"error": "slow down"})

    provider = OpenAICompatibleProvider(
        base_url="https://api.example.com/v1",
        api_key="key",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(RateLimited) as caught:
        asyncio.run(
            provider.complete(
                model="m",
                messages=(Message(role="user", content="hi"),),
                schema=Decision,
                max_output_tokens=10,
            )
        )
    assert caught.value.retry_after_seconds == 42.0
    assert isinstance(caught.value, LLMError)


def test_the_openai_style_reply_may_arrive_in_a_code_fence() -> None:
    body = {
        "choices": [{"message": {"content": '```json\n{"action":"study"}\n```'}}],
        "usage": {"prompt_tokens": 3, "completion_tokens": 4},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    provider = OpenAICompatibleProvider(
        base_url="https://api.example.com/v1",
        api_key="key",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    reply = asyncio.run(
        provider.complete(
            model="m",
            messages=(Message(role="user", content="hi"),),
            schema=Decision,
            max_output_tokens=10,
        )
    )
    assert Decision.model_validate_json(reply.text).action == "study"


def test_the_checked_in_config_uses_all_free_providers_before_paid_fallback() -> None:
    path = Path(__file__).resolve().parents[2] / "config" / "llm.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    client = LLMClient(config=raw, providers={}, ledger=Ledger())
    for role in ("router_intent", "discovery_planner", "discovery_researcher", "discovery_analyst"):
        chain: list[str] = []
        name: str | None = client.roles[role]
        while name is not None and name not in chain:
            chain.append(name)
            name = client.fallback.get(name)
        assert client.tiers[chain[0]].free
        free_prefix = [item for item in chain if client.tiers[item].free]
        assert len(free_prefix) >= 3
        first_paid = chain[len(free_prefix)]
        assert first_paid in {"mid", "discovery"}
        assert not client.tiers[first_paid].free
        assert client.input_limit(role) >= 16000


def test_when_every_model_fails_the_last_failure_is_reported() -> None:
    from trader.agents.llm import InvalidModelOutput

    providers = {"gemini": Scripted(BAD), "groq": Scripted(BAD), "anthropic": Scripted(BAD)}
    with pytest.raises(InvalidModelOutput):
        ask(build(providers))
    providers = {
        "gemini": Scripted(LLMError("model endpoint returned HTTP 500")),
        "groq": Scripted(LLMError("model endpoint returned HTTP 500")),
        "anthropic": Scripted(LLMError("model endpoint returned HTTP 500")),
    }
    from trader.agents.llm import ModelUnavailable

    with pytest.raises(ModelUnavailable, match="HTTP 500"):
        ask(build(providers))


def test_an_overloaded_503_rests_the_model_without_a_health_failure() -> None:
    clock = Clock()
    gemini = Scripted(RateLimited(30.0))
    client = build({"gemini": gemini, "groq": Scripted(GOOD)}, clock)
    for _ in range(4):
        assert ask(client).model == "groq-model"
        clock.now += timedelta(seconds=31)
    assert (
        gemini.calls == 4
    )  # tried again after each rest; the circuit never opened for ten minutes


def test_a_503_reply_becomes_a_thirty_second_rest() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "overloaded"})

    provider = OpenAICompatibleProvider(
        base_url="https://api.example.com/v1",
        api_key="key",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(RateLimited) as caught:
        asyncio.run(
            provider.complete(
                model="m",
                messages=(Message(role="user", content="hi"),),
                schema=Decision,
                max_output_tokens=10,
            )
        )
    assert caught.value.retry_after_seconds == 30.0


def shared_client() -> LLMClient:
    cfg = config()
    cfg["share"] = {"gem": "groq"}
    return LLMClient(
        config=cfg,
        providers={"gemini": Scripted(GOOD), "groq": Scripted(GOOD), "anthropic": Scripted(GOOD)},
        ledger=Ledger(),
        clock=Clock(),
    )


def test_shared_free_tiers_alternate_between_the_two_providers() -> None:
    client = shared_client()
    served = [client._select_tier("gem")[0].model for _ in range(4)]
    assert served == ["gem-model", "groq-model", "gem-model", "groq-model"]


def test_a_shared_pair_still_falls_through_to_claude() -> None:
    client = shared_client()
    for _ in range(2):
        tier, _used = client._select_tier("gem", {"gem", "groq"})
        assert tier.model == "claude-model"


def test_only_free_tiers_may_share_load() -> None:
    cfg = config()
    cfg["share"] = {"gem": "claude"}
    with pytest.raises(ValueError):
        LLMClient(config=cfg, providers={}, ledger=Ledger(), clock=Clock())


@pytest.mark.parametrize("shared", [False, True])
def test_a_looping_fallback_chain_ends_when_nothing_is_available(shared: bool) -> None:
    cfg = config()
    cfg["fallback"] = {"gem": "groq", "groq": "claude", "claude": "groq"}
    if shared:
        cfg["share"] = {"gem": "groq"}
    client = LLMClient(config=cfg, providers={}, ledger=Ledger(), clock=Clock())
    for _ in range(2):
        with pytest.raises(ModelUnavailable):
            client._select_tier("gem")


def test_a_null_fallback_is_a_valid_free_only_chain_terminator() -> None:
    cfg = config()
    cfg["fallback"] = {"gem": "groq", "groq": None}
    client = LLMClient(config=cfg, providers={}, ledger=Ledger(), clock=Clock())
    with pytest.raises(ModelUnavailable):
        client._select_tier("gem")
