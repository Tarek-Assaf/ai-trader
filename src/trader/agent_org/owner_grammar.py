"""Owner-order grammar and isolated single-sender executor contracts.

These contracts are shadow-only and broker-neutral. They validate owner intent
and prove that only the Executor's injected writer can be called, without
granting any agent access to credentials or risk configuration.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OwnerOrder(BaseModel):
    """A bounded owner order intent; execution still applies code-floor checks."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    account: str = Field(min_length=1)
    instrument: str = Field(min_length=1)
    side: Literal["buy", "sell"]
    size: float = Field(gt=0.0, allow_inf_nan=False)
    stop: float = Field(gt=0.0, allow_inf_nan=False)
    take_profits: tuple[float, ...] = ()

    @field_validator("instrument")
    @classmethod
    def normalize_instrument(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized or not re.fullmatch(r"[A-Z0-9._-]+", normalized):
            raise ValueError("instrument must be a simple symbol")
        return normalized

    @field_validator("take_profits")
    @classmethod
    def positive_targets(cls, values: tuple[float, ...]) -> tuple[float, ...]:
        if any(
            not isinstance(value, (int, float))
            or value != value
            or value in (float("inf"), float("-inf"))
            or value <= 0
            for value in values
        ):
            raise ValueError("take-profit levels must be positive")
        return values


def parse_owner_order(text: str) -> OwnerOrder:
    """Parse the small, explicit owner grammar; never infer a missing stop.

    Example: BUY US100 account=02 size=1 stop=25822.6 tp=25899.7,25938.2.
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("owner order text is required")
    tokens = text.strip().split()
    if len(tokens) < 2:
        raise ValueError("expected SIDE INSTRUMENT and explicit stop")
    side_text = tokens[0].casefold()
    if side_text == "buy":
        side: Literal["buy", "sell"] = "buy"
    elif side_text == "sell":
        side = "sell"
    else:
        raise ValueError("side must be BUY or SELL")
    fields: dict[str, str] = {}
    for token in tokens[2:]:
        key, separator, value = token.partition("=")
        if not separator or key.casefold() not in {"account", "size", "stop", "tp"}:
            raise ValueError("unsupported owner-order field")
        if key.casefold() in fields:
            raise ValueError(f"duplicate owner-order field: {key}")
        fields[key.casefold()] = value
    if "size" not in fields or "stop" not in fields:
        raise ValueError("owner orders require explicit size and stop")
    targets = tuple(float(item) for item in fields.get("tp", "").split(",") if item)
    return OwnerOrder(
        account=fields.get("account", "01"),
        instrument=tokens[1],
        side=side,
        size=float(fields["size"]),
        stop=float(fields["stop"]),
        take_profits=targets,
    )
