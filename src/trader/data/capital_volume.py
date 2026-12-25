"""Pure validation for Capital.com's optional candle volume field.

The validator is deliberately independent of the recorder and trading paths.  A caller may
record the returned rejection reason, but this module never changes a gate or makes a trading
decision.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from math import isfinite
from typing import Any

ABSENT = "absent"
NEGATIVE = "negative"
NON_INTEGRAL = "non_integral"
MALFORMED = "malformed"


@dataclass(frozen=True, slots=True)
class VolumeValidation:
    """Normalized broker value and a reason when it was not retained."""

    value: int | None
    reason: str | None = None


def validate_last_traded_volume(raw: Any) -> VolumeValidation:
    """Validate one raw ``lastTradedVolume`` value without coercing malformed data.

    ``None`` means the broker did not provide a usable value.  Zero is valid and is kept as
    zero; consumers must distinguish it from ``None``.  Numeric values that represent an
    integer are normalized to ``int``.  Strings, booleans, NaN/infinity and fractional values
    are rejected rather than guessed.
    """

    if raw is None:
        return VolumeValidation(None, ABSENT)
    if isinstance(raw, bool):
        return VolumeValidation(None, MALFORMED)
    if isinstance(raw, int):
        return VolumeValidation(None, NEGATIVE) if raw < 0 else VolumeValidation(raw)
    if isinstance(raw, float):
        if not isfinite(raw):
            return VolumeValidation(None, MALFORMED)
        if not raw.is_integer():
            return VolumeValidation(None, NON_INTEGRAL)
        value = int(raw)
        return VolumeValidation(None, NEGATIVE) if value < 0 else VolumeValidation(value)
    if isinstance(raw, Decimal):
        if not raw.is_finite():
            return VolumeValidation(None, MALFORMED)
        if raw != raw.to_integral_value():
            return VolumeValidation(None, NON_INTEGRAL)
        value = int(raw)
        return VolumeValidation(None, NEGATIVE) if value < 0 else VolumeValidation(value)
    return VolumeValidation(None, MALFORMED)


@dataclass(slots=True)
class VolumeRejectionMetric:
    """Small in-memory metric collector for rejected/absent broker values."""

    counts: dict[str, int] = field(default_factory=dict)

    def observe(self, result: VolumeValidation) -> None:
        """Record a validation reason; valid values do not increment the metric."""

        if result.reason is not None:
            self.counts[result.reason] = self.counts.get(result.reason, 0) + 1

    @property
    def total(self) -> int:
        return sum(self.counts.values())
