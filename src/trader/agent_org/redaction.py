"""Deterministic redaction for agent-facing evidence and audit records.

External responses and broker/provider metadata are data, not instructions.  This
module removes credential-shaped fields before a payload can cross an agent
boundary; it never changes the live trading or risk configuration.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

_SECRET_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "authorization",
        "bearer",
        "cst",
        "credentials",
        "password",
        "secret",
        "security_token",
        "token",
        "x-security-token",
    }
)


def _is_secret_key(key: object) -> bool:
    normalized = str(key).strip().lower().replace("-", "_")
    return (
        normalized in _SECRET_KEYS
        or normalized.endswith("_token")
        or normalized.endswith("_secret")
    )


def redact(value: Any, *, replacement: str = "[REDACTED]") -> Any:
    """Return a JSON-like copy with credential-shaped values removed.

    Mapping keys are compared case-insensitively. Lists/tuples are preserved as
    their corresponding sequence type where practical; unknown objects are
    represented by ``str`` rather than being passed into an agent prompt.
    """

    if isinstance(value, Mapping):
        return {
            str(key): replacement if _is_secret_key(key) else redact(item, replacement=replacement)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item, replacement=replacement) for item in value]
    if isinstance(value, tuple):
        return tuple(redact(item, replacement=replacement) for item in value)
    if isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray):
        return [redact(item, replacement=replacement) for item in value]
    if value is None or isinstance(value, str | int | float | bool):
        return value
    return str(value)
