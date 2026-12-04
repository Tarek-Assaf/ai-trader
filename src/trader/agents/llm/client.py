"""Typed provider routing, spend caps, fallback and health circuit breakers."""

from __future__ import annotations

import asyncio
import math
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import RLock
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy import Engine

from trader.agents.llm.ledger import SqlUsageLedger
from trader.agents.llm.types import (
    InvalidModelOutput,
    LLMError,
    Message,
    ModelUnavailable,
    Provider,
    RateLimited,
    TypedResult,
    UsageLedger,
    request_bytes,
)

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True, slots=True)
class Tier:
    name: str
    provider: str
    model: str
    max_input_tokens: int
    max_output_tokens: int
    input_usd_per_million: Decimal
    output_usd_per_million: Decimal
    free: bool = False  # free-tier models cost nothing and never count against the budget

    def maximum_cost(self) -> Decimal:
        if self.free:
            return Decimal(0)
        return (
            Decimal(self.max_input_tokens) * self.input_usd_per_million
            + Decimal(self.max_output_tokens) * self.output_usd_per_million
        ) / Decimal(1_000_000)

    def actual_cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        if self.free:
            return Decimal(0)
        return (
            Decimal(input_tokens) * self.input_usd_per_million
            + Decimal(output_tokens) * self.output_usd_per_million
        ) / Decimal(1_000_000)


def _parse_tier(name: str, value: Mapping[str, Any]) -> Tier:
    free = bool(value.get("free", False))
    return Tier(
        name=name,
        provider=str(value["provider"]),
        model=str(value["model"]),
        max_input_tokens=int(value["max_input_tokens"]),
        max_output_tokens=int(value["max_output_tokens"]),
        input_usd_per_million=Decimal(
            str(value.get("input_usd_per_million", 0) if free else value["input_usd_per_million"])
        ),
        output_usd_per_million=Decimal(
            str(value.get("output_usd_per_million", 0) if free else value["output_usd_per_million"])
        ),
        free=free,
    )


# A rate-limited model is skipped for the provider's Retry-After, or 60 seconds when it gives none.
# Repeated limits (for example a daily quota) back off to at most one hour.
RATE_LIMIT_BASE_SECONDS = 60.0
RATE_LIMIT_MAX_SECONDS = 3600.0
MAX_ATTEMPTS = 8


@dataclass(slots=True)
class _Circuit:
    failures: int = 0
    open_until: datetime | None = None


class LLMClient:
    """Route typed requests by role config while enforcing durable usage limits."""

    def __init__(
        self,
        *,
        config: Mapping[str, Any],
        providers: Mapping[str, Provider],
        ledger: UsageLedger,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.providers = dict(providers)
        self.ledger = ledger
        self._clock = clock
        self._monotonic = monotonic
        self._lock = RLock()
        try:
            self.roles: dict[str, str] = {
                str(role): str(tier) for role, tier in config["roles"].items()
            }
            self.fallback: dict[str, str | None] = {
                str(name): (None if fallback is None else str(fallback))
                for name, fallback in config["fallback"].items()
            }
            # Optional: tier -> partner tier. Calls to the first alternate with the partner so both
            # providers carry the work and each stays further from its own rate limit.
            self.share: dict[str, str] = {
                str(name): str(partner) for name, partner in (config.get("share") or {}).items()
            }
            health = config["health_probe"]
            self.probe_interval = timedelta(minutes=int(health["interval_minutes"]))
            self.probe_timeout_seconds = float(health["timeout_seconds"])
            self.failures_to_open = int(health["failures_to_open"])
            self.cooldown = timedelta(minutes=int(health["cooldown_minutes"]))
            self.tiers = {
                str(name): _parse_tier(str(name), value) for name, value in config["tiers"].items()
            }
        except (KeyError, TypeError, ValueError, ArithmeticError):
            raise ValueError("invalid LLM configuration") from None
        self._validate_config()
        self._circuits = {name: _Circuit() for name in self.tiers}
        # (provider, model) -> (usable again at, consecutive rate limits)
        self._limited: dict[tuple[str, str], tuple[datetime, int]] = {}
        self._turns: dict[str, int] = {}

    @classmethod
    def from_environment(
        cls,
        *,
        config: Mapping[str, Any],
        ledger: UsageLedger | None = None,
        engine: Engine | None = None,
        client: Any = None,
        timeout_seconds: float = 30,
    ) -> LLMClient:
        """Build configured providers and a durable ledger, without requiring hosted keys."""
        from trader.agents.llm.providers import AnthropicProvider, OpenAICompatibleProvider

        if ledger is None:
            if engine is None:
                raise ValueError("an engine or usage ledger is required")
            try:
                budget = config["budget"]
                ledger = SqlUsageLedger(
                    engine,
                    daily_cap_usd=Decimal(str(budget["daily_usd_cap"])),
                    monthly_cap_usd=Decimal(str(budget["monthly_usd_cap"])),
                )
            except (KeyError, TypeError, ValueError, ArithmeticError):
                raise ValueError("invalid LLM spend budget configuration") from None

        providers: dict[str, Provider] = {}
        for name, provider_config in config.get("providers", {}).items():
            kind = provider_config.get("kind")
            key_name = provider_config.get("api_key_env", "")
            key = os.environ.get(key_name) if key_name else None
            base_url = str(provider_config.get("base_url", ""))
            if kind == "anthropic" and key:
                providers[name] = AnthropicProvider(
                    api_key=key, base_url=base_url, client=client, timeout_seconds=timeout_seconds
                )
            elif kind == "openai_compatible" and (key or not key_name):
                providers[name] = OpenAICompatibleProvider(
                    base_url=base_url,
                    api_key=key,
                    reasoning_effort=(
                        str(provider_config["reasoning_effort"])
                        if provider_config.get("reasoning_effort") is not None
                        else None
                    ),
                    client=client,
                    timeout_seconds=timeout_seconds,
                )
        return cls(config=config, providers=providers, ledger=ledger)

    def _validate_config(self) -> None:
        if not self.tiers or not self.roles:
            raise ValueError("at least one LLM tier and role are required")
        if (
            self.probe_interval.total_seconds() <= 0
            or self.probe_timeout_seconds <= 0
            or not math.isfinite(self.probe_timeout_seconds)
            or self.failures_to_open < 1
            or self.cooldown.total_seconds() <= 0
        ):
            raise ValueError("invalid LLM health probe configuration")
        for name, tier in self.tiers.items():
            if (
                not tier.provider
                or not tier.model
                or tier.max_input_tokens < 1
                or tier.max_output_tokens < 1
                or not tier.input_usd_per_million.is_finite()
                or not tier.output_usd_per_million.is_finite()
                or tier.input_usd_per_million < 0
                or tier.output_usd_per_million < 0
                or (
                    not tier.free
                    and (tier.input_usd_per_million == 0 or tier.output_usd_per_million == 0)
                )
            ):
                raise ValueError(f"invalid model tier: {name}")
        for role, tier_name in self.roles.items():
            if not role or tier_name not in self.tiers:
                raise ValueError("each role must reference a configured tier")
        for name, fallback_tier in self.fallback.items():
            if name not in self.tiers:
                raise ValueError("fallbacks must reference configured tiers")
            if fallback_tier is not None and (
                fallback_tier not in self.tiers or name == fallback_tier
            ):
                raise ValueError("fallbacks must reference a different configured tier")
        for name, partner in self.share.items():
            if name not in self.tiers or partner not in self.tiers or name == partner:
                raise ValueError("shared tiers must reference a different configured tier")
            if not (self.tiers[name].free and self.tiers[partner].free):
                raise ValueError("only free tiers may share load")

    def _select_tier(self, requested: str, excluded: set[str] | None = None) -> tuple[Tier, bool]:
        now = self._clock()
        visited: set[str] = set()
        excluded = excluded or set()
        name: str | None = requested
        fallback_used = False
        with self._lock:
            pending: list[str] = []
            partner = self.share.get(requested)
            if partner is not None:
                turn = self._turns.get(requested, 0)
                self._turns[requested] = turn + 1
                if turn % 2 == 1:
                    # This call goes to the partner first; the requested tier is tried right after.
                    name = partner
                    pending.append(requested)
            while name is not None and name not in visited:
                visited.add(name)
                tier = self.tiers[name]
                circuit = self._circuits[name]
                is_open = circuit.open_until is not None and now < circuit.open_until
                if (
                    name not in excluded
                    and not is_open
                    and tier.provider in self.providers
                    and not self._is_limited(tier, now)
                ):
                    return tier, fallback_used
                name = pending.pop() if pending else self.fallback.get(name)
                if name is not None and name == partner and name in visited:
                    name = self.fallback.get(name)  # step over the partner already tried, once only
                fallback_used = True
        raise ModelUnavailable("configured model and its fallbacks are unavailable")

    def _is_limited(self, tier: Tier, now: datetime) -> bool:
        entry = self._limited.get((tier.provider, tier.model))
        return entry is not None and now < entry[0]

    def _note_rate_limit(self, tier: Tier, retry_after: float | None) -> None:
        """Park a rate-limited model; other models and providers keep working meanwhile."""
        now = self._clock()
        key = (tier.provider, tier.model)
        with self._lock:
            streak = self._limited.get(key, (now, 0))[1] + 1
            seconds = (
                retry_after
                if retry_after is not None
                else RATE_LIMIT_BASE_SECONDS * 2 ** (streak - 1)
            )
            seconds = max(1.0, min(seconds, RATE_LIMIT_MAX_SECONDS))
            self._limited[key] = (now + timedelta(seconds=seconds), streak)

    def _note_served(self, tier: Tier) -> None:
        with self._lock:
            self._limited.pop((tier.provider, tier.model), None)

    def _record_health(self, tier_name: str, succeeded: bool) -> None:
        now = self._clock()
        with self._lock:
            circuit = self._circuits[tier_name]
            if succeeded:
                circuit.failures = 0
                circuit.open_until = None
            else:
                circuit.failures += 1
                if circuit.failures >= self.failures_to_open:
                    circuit.open_until = now + self.cooldown

    def input_limit(self, role: str) -> int:
        """Largest request every tier that may serve this role (fallbacks included) accepts."""
        name: str | None = self.roles[role]
        limits: dict[str, int] = {}
        while name is not None and name not in limits:
            limits[name] = self.tiers[name].max_input_tokens
            name = self.fallback.get(name)
        return min(limits.values())

    async def complete(
        self, role: str, messages: tuple[Message, ...], schema: type[T]
    ) -> TypedResult[T]:
        """Complete a role-configured call and route provider failures to its fallback."""
        if (
            role not in self.roles
            or not messages
            or any(
                item.role not in {"system", "user", "assistant"}
                or not isinstance(item.content, str)
                for item in messages
            )
            or not any(item.role in {"user", "assistant"} for item in messages)
        ):
            raise ValueError("known role and at least one message are required")
        requested = self.roles[role]
        excluded: set[str] = set()
        last_invalid = False
        last_error = ""
        for _attempt in range(MAX_ATTEMPTS):
            try:
                tier, fallback_used = self._select_tier(requested, excluded)
            except ModelUnavailable:
                if not excluded:
                    raise
                break  # every model in the chain was tried; report the last failure below
            provider = self.providers[tier.provider]
            if request_bytes(messages) > tier.max_input_tokens:
                raise LLMError("request exceeds the configured input budget")
            reserve = tier.maximum_cost()
            reservation_id = self.ledger.reserve(role=role, model=tier.model, maximum_cost=reserve)
            started = self._monotonic()
            try:
                reply = await provider.complete(
                    model=tier.model,
                    messages=messages,
                    schema=schema,
                    max_output_tokens=tier.max_output_tokens,
                )
            except RateLimited as exc:
                # Not a health failure: skip this model for now and use the next one at once.
                elapsed = max(0, int((self._monotonic() - started) * 1000))
                self.ledger.settle(
                    reservation_id,
                    input_tokens=0,
                    output_tokens=0,
                    cost_usd=Decimal(0),
                    latency_ms=elapsed,
                    outcome="error",
                )
                self._note_rate_limit(tier, exc.retry_after_seconds)
                excluded.add(tier.name)
                last_invalid = False
                last_error = "rate limited"
                continue
            except LLMError as exc:
                last_error = str(exc)  # LLMError text never carries a request, reply or key
                elapsed = max(0, int((self._monotonic() - started) * 1000))
                self.ledger.settle(
                    reservation_id,
                    input_tokens=0,
                    output_tokens=0,
                    cost_usd=Decimal(0),
                    latency_ms=elapsed,
                    outcome="error",
                )
                self._record_health(tier.name, False)
                excluded.add(tier.name)
                last_invalid = False
                continue
            if (
                isinstance(reply.input_tokens, bool)
                or not isinstance(reply.input_tokens, int)
                or reply.input_tokens < 0
                or isinstance(reply.output_tokens, bool)
                or not isinstance(reply.output_tokens, int)
                or reply.output_tokens < 0
                or reply.input_tokens > tier.max_input_tokens
                or reply.output_tokens > tier.max_output_tokens
            ):
                self.ledger.settle(
                    reservation_id,
                    input_tokens=0,
                    output_tokens=0,
                    cost_usd=Decimal(0),
                    latency_ms=max(0, int((self._monotonic() - started) * 1000)),
                    outcome="error",
                )
                self._record_health(tier.name, False)
                excluded.add(tier.name)
                last_invalid = False
                continue
            cost = tier.actual_cost(reply.input_tokens, reply.output_tokens)
            try:
                value = schema.model_validate_json(reply.text)
            except ValidationError:
                self.ledger.settle(
                    reservation_id,
                    input_tokens=reply.input_tokens,
                    output_tokens=reply.output_tokens,
                    cost_usd=cost,
                    latency_ms=max(0, int((self._monotonic() - started) * 1000)),
                    outcome="invalid_output",
                )
                self._record_health(tier.name, False)
                excluded.add(tier.name)
                last_invalid = True
                continue
            latency = max(0, int((self._monotonic() - started) * 1000))
            self.ledger.settle(
                reservation_id,
                input_tokens=reply.input_tokens,
                output_tokens=reply.output_tokens,
                cost_usd=cost,
                latency_ms=latency,
                outcome="success",
            )
            self._record_health(tier.name, True)
            self._note_served(tier)
            return TypedResult(
                value=value,
                role=role,
                model=tier.model,
                input_tokens=reply.input_tokens,
                output_tokens=reply.output_tokens,
                cost_usd=cost,
                latency_ms=latency,
                fallback_used=fallback_used,
            )
        if last_invalid:
            raise InvalidModelOutput("model output failed schema validation safely")
        detail = f": {last_error}" if last_error else ""
        raise ModelUnavailable(f"model and configured fallback failed safely{detail}") from None

    async def run_health_probes(self) -> dict[str, bool]:
        """Probe each configured tier once; caller schedules this at the configured interval."""

        class Probe(BaseModel):
            ok: bool

        results: dict[str, bool] = {}
        for name in self.tiers:
            if self.tiers[name].free:
                continue  # free quotas are not spent on probes; a limited model just cools down
            try:
                result = await asyncio.wait_for(
                    self._complete_tier(
                        name,
                        (Message(role="user", content='Return {"ok":true}.'),),
                        Probe,
                    ),
                    timeout=self.probe_timeout_seconds,
                )
                healthy = result.value.ok is True
            except (LLMError, TimeoutError):
                healthy = False
            self._record_health(name, healthy)
            results[name] = healthy
        return results

    async def run_health_monitor(self, stop: asyncio.Event) -> None:
        """Run configured probes until cancelled; this explicit timer is the health schedule."""
        while not stop.is_set():
            await self.run_health_probes()
            try:
                await asyncio.wait_for(stop.wait(), timeout=self.probe_interval.total_seconds())
            except TimeoutError:
                continue

    async def _complete_tier(
        self, tier_name: str, messages: tuple[Message, ...], schema: type[T]
    ) -> TypedResult[T]:
        tier = self.tiers[tier_name]
        provider = self.providers.get(tier.provider)
        if provider is None:
            raise ModelUnavailable("probe provider is not configured")
        probe_input_limit = min(128, tier.max_input_tokens)
        probe_output_limit = min(16, tier.max_output_tokens)
        probe_tier = Tier(
            name=tier.name,
            provider=tier.provider,
            model=tier.model,
            max_input_tokens=probe_input_limit,
            max_output_tokens=probe_output_limit,
            input_usd_per_million=tier.input_usd_per_million,
            output_usd_per_million=tier.output_usd_per_million,
            free=tier.free,
        )
        reservation_id = self.ledger.reserve(
            role="health_probe", model=tier.model, maximum_cost=probe_tier.maximum_cost()
        )
        started = self._monotonic()
        try:
            reply = await provider.complete(
                model=tier.model,
                messages=messages,
                schema=schema,
                max_output_tokens=probe_output_limit,
            )
        except LLMError:
            self.ledger.settle(
                reservation_id,
                input_tokens=0,
                output_tokens=0,
                cost_usd=Decimal(0),
                latency_ms=max(0, int((self._monotonic() - started) * 1000)),
                outcome="error",
            )
            raise ModelUnavailable("health probe failed safely") from None
        if (
            isinstance(reply.input_tokens, bool)
            or not isinstance(reply.input_tokens, int)
            or reply.input_tokens < 0
            or isinstance(reply.output_tokens, bool)
            or not isinstance(reply.output_tokens, int)
            or reply.output_tokens < 0
            or reply.input_tokens > probe_input_limit
            or reply.output_tokens > probe_output_limit
        ):
            self.ledger.settle(
                reservation_id,
                input_tokens=0,
                output_tokens=0,
                cost_usd=Decimal(0),
                latency_ms=max(0, int((self._monotonic() - started) * 1000)),
                outcome="error",
            )
            raise LLMError("probe token use exceeds configured limits")
        cost = tier.actual_cost(reply.input_tokens, reply.output_tokens)
        try:
            value = schema.model_validate_json(reply.text)
        except ValidationError:
            self.ledger.settle(
                reservation_id,
                input_tokens=reply.input_tokens,
                output_tokens=reply.output_tokens,
                cost_usd=cost,
                latency_ms=max(0, int((self._monotonic() - started) * 1000)),
                outcome="invalid_output",
            )
            raise InvalidModelOutput("health probe response was invalid") from None
        latency = max(0, int((self._monotonic() - started) * 1000))
        self.ledger.settle(
            reservation_id,
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
            cost_usd=cost,
            latency_ms=latency,
            outcome="success",
        )
        return TypedResult(
            value,
            "health_probe",
            tier.model,
            reply.input_tokens,
            reply.output_tokens,
            cost,
            latency,
        )
