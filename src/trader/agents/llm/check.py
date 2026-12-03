"""Live check of the free-tier models: one small structured call per distinct model.

Run inside the container: ``python -m trader.agents.llm.check``. It reports one status line per
model (ok, no_key, rate_limited, invalid_output, timeout or error) with latency and token counts.
It never prints a key, a prompt or a model reply. Paid models are skipped unless asked for.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from trader.agents.llm.client import LLMClient, Tier
from trader.agents.llm.types import LLMError, Message, RateLimited

CALL_TIMEOUT_SECONDS = 60.0

PROMPT = (
    "Describe a simple moving-average crossover trading idea. Give a one-sentence summary "
    "and exactly three short steps for testing it on historical data."
)


class CheckAnswer(BaseModel):
    summary: str
    steps: list[str]


@dataclass(frozen=True, slots=True)
class CheckResult:
    tier: str
    provider: str
    model: str
    status: str
    detail: str
    seconds: float
    input_tokens: int
    output_tokens: int


class _NoLedger:
    """The check records nothing: it is a connectivity test, not agent usage."""

    def reserve(self, *, role: str, model: str, maximum_cost: Decimal) -> str:
        return "check"

    def settle(self, reservation_id: str, **values: Any) -> None:
        return None


def extra_tier(spec: str) -> Tier:
    """``provider:model`` -> a free tier used only to test a model name before it is configured."""
    provider, _, model = spec.partition(":")
    if not provider or not model:
        raise ValueError("expected provider:model, for example gemini:gemini-3.5-flash-lite")
    return Tier(
        name=f"extra:{model}",
        provider=provider,
        model=model,
        max_input_tokens=16000,
        max_output_tokens=4000,
        input_usd_per_million=Decimal(0),
        output_usd_per_million=Decimal(0),
        free=True,
    )


async def check_tiers(
    client: LLMClient,
    *,
    pause_seconds: float = 2.0,
    include_paid: bool = False,
    extra: Sequence[Tier] = (),
) -> list[CheckResult]:
    """Call each distinct provider/model once with its real output limit."""
    results: list[CheckResult] = []
    seen: set[tuple[str, str]] = set()
    for tier in (*client.tiers.values(), *extra):
        key = (tier.provider, tier.model)
        if key in seen or (not tier.free and not include_paid):
            continue
        seen.add(key)
        provider = client.providers.get(tier.provider)
        if provider is None:
            results.append(
                CheckResult(tier.name, tier.provider, tier.model, "no_key", "", 0.0, 0, 0)
            )
            continue
        started = time.monotonic()
        status, detail, tokens_in, tokens_out = "ok", "", 0, 0
        try:
            reply = await asyncio.wait_for(
                provider.complete(
                    model=tier.model,
                    messages=(Message(role="user", content=PROMPT),),
                    schema=CheckAnswer,
                    max_output_tokens=tier.max_output_tokens,
                ),
                timeout=CALL_TIMEOUT_SECONDS,
            )
            tokens_in, tokens_out = reply.input_tokens, reply.output_tokens
            try:
                CheckAnswer.model_validate_json(reply.text)
            except ValueError:
                status, detail = "invalid_output", "reply was not the requested JSON"
        except RateLimited as exc:
            status = "rate_limited"
            if exc.retry_after_seconds is not None:
                detail = f"retry after {exc.retry_after_seconds:.0f}s"
        except TimeoutError:
            status, detail = "timeout", f"no reply within {CALL_TIMEOUT_SECONDS:.0f}s"
        except LLMError as exc:
            status, detail = "error", str(exc)  # LLMError text never carries keys or replies
        results.append(
            CheckResult(
                tier.name,
                tier.provider,
                tier.model,
                status,
                detail,
                round(time.monotonic() - started, 2),
                tokens_in,
                tokens_out,
            )
        )
        await asyncio.sleep(pause_seconds)
    return results


def format_results(results: list[CheckResult]) -> str:
    lines = [
        f"{r.provider:<11} {r.model:<34} {r.status:<14} {r.seconds:>6.2f}s "
        f"in={r.input_tokens} out={r.output_tokens} {r.detail}".rstrip()
        for r in results
    ]
    working = sum(1 for r in results if r.status == "ok")
    lines.append(f"{working} of {len(results)} models answered correctly")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-paid", action="store_true", help="also call the Claude tiers")
    parser.add_argument("--pause", type=float, default=2.0, help="seconds between calls")
    parser.add_argument(
        "--extra",
        action="append",
        default=[],
        metavar="PROVIDER:MODEL",
        help="also test a model name that is not configured yet (repeatable)",
    )
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[4]
    config = yaml.safe_load((root / "config" / "llm.yaml").read_text(encoding="utf-8"))
    client = LLMClient.from_environment(config=config, ledger=_NoLedger())
    results = asyncio.run(
        check_tiers(
            client,
            pause_seconds=args.pause,
            include_paid=args.include_paid,
            extra=[extra_tier(spec) for spec in args.extra],
        )
    )
    print(format_results(results))
    return 0 if results and all(r.status in {"ok", "no_key"} for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
