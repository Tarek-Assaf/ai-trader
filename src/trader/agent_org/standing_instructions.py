"""In-memory standing-instruction cache for the Trade Manager hot path.

The cache is deliberately independent from broker and risk code. It returns only
validated, time-bounded StandingInstruction objects; missing or expired entries
return ``None`` so callers fall back to current code behaviour.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from threading import RLock

from .interfaces import StandingInstruction

_Key = tuple[str, str, str]
_DEFAULT_MAX_ENTRIES = 256


class StandingInstructionCache:
    """Thread-safe, bounded cache keyed by account, instrument and session."""

    def __init__(
        self,
        instructions: Iterable[StandingInstruction] = (),
        *,
        max_entries: int = _DEFAULT_MAX_ENTRIES,
    ) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be at least 1")
        self._items: dict[_Key, StandingInstruction] = {}
        self._max_entries = max_entries
        self._lock = RLock()
        for instruction in instructions:
            self.put(instruction)

    @staticmethod
    def _key(instruction: StandingInstruction) -> _Key:
        return instruction.account, instruction.instrument, instruction.session

    @staticmethod
    def _require_aware(value: datetime) -> None:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("standing-instruction timestamps must be timezone-aware")

    @classmethod
    def _validate(cls, instruction: StandingInstruction) -> None:
        cls._require_aware(instruction.valid_from)
        cls._require_aware(instruction.valid_until)
        if instruction.valid_until <= instruction.valid_from:
            raise ValueError("valid_until must be after valid_from")

    def put(self, instruction: StandingInstruction) -> None:
        """Atomically replace the instruction, evicting the oldest key if full."""
        self._validate(instruction)
        key = self._key(instruction)
        with self._lock:
            if key not in self._items and len(self._items) >= self._max_entries:
                oldest_key = next(iter(self._items))
                del self._items[oldest_key]
            self._items[key] = instruction

    def get(
        self,
        account: str,
        instrument: str,
        session: str,
        *,
        now: datetime | None = None,
    ) -> StandingInstruction | None:
        """Return the active instruction, or ``None`` for a miss or expiry."""
        at = now or datetime.now(UTC)
        self._require_aware(at)
        with self._lock:
            instruction = self._items.get((account, instrument, session))
        if instruction is None or at < instruction.valid_from or at >= instruction.valid_until:
            return None
        return instruction

    def remove(self, account: str, instrument: str, session: str) -> bool:
        """Remove one cached instruction and report whether it existed."""
        with self._lock:
            return self._items.pop((account, instrument, session), None) is not None

    def clear(self) -> None:
        """Remove all cached instructions."""
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)
