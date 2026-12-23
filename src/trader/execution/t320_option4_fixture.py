"""Paper-only fixture for T-320's two-pool leg-submission design.

This module deliberately has no broker, journal, or runtime imports.  It is a
deterministic prototype used to exercise the open/confirm state machine before
the option-4 path is enabled in a deployment.  ``enabled`` defaults to false;
the production execution composition does not import this fixture.
"""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import StrEnum


class FixtureOutcome(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    AMBIGUOUS = "ambiguous"
    PARTIAL = "partial"


@dataclass(frozen=True)
class Option4FixtureLeg:
    """One synthetic leg and the deterministic result of each broker phase."""

    client_order_id: str
    open_outcome: FixtureOutcome = FixtureOutcome.ACCEPTED
    confirm_outcome: FixtureOutcome = FixtureOutcome.ACCEPTED


@dataclass(frozen=True)
class Option4FixtureResult:
    """Fail-closed result and phase evidence for a fixture run."""

    path: str
    accepted: bool
    paused: bool
    opened: tuple[str, ...]
    confirmed: tuple[str, ...]
    failed: tuple[str, ...]
    ambiguous: tuple[str, ...]
    reason: str
    events: tuple[str, ...]


class Option4FixtureRunner:
    """Run the option-4 open pool followed by a confirmation pool.

    The runner is intentionally inert unless ``enabled=True`` is supplied by a
    test or paper-only harness.  It never retries an ambiguous mutation and it
    never converts an unconfirmed broker reference into an accepted leg.
    """

    def __init__(self, *, enabled: bool = False, max_workers: int = 3) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self.enabled = enabled
        self.max_workers = max_workers

    def run(
        self,
        legs: Iterable[Option4FixtureLeg],
        *,
        guardian_ok: bool = True,
        lease_ok: bool = True,
        reconcile_ok: bool = True,
        post_submit_reconcile_ok: bool = True,
    ) -> Option4FixtureResult:
        items = tuple(legs)
        if not self.enabled:
            return self._paused("option4 fixture is disabled", path="staged")
        if len(items) != 3:
            return self._paused("exactly three legs are required", path="option4")
        ids = tuple(leg.client_order_id for leg in items)
        if any(not order_id.strip() for order_id in ids):
            return self._paused("client order id is empty", path="option4")
        if len(set(ids)) != len(ids):
            return self._paused("duplicate client order id", path="option4")
        if not guardian_ok:
            return self._paused("Guardian mismatch", path="option4")
        if not lease_ok:
            return self._paused("lease loss", path="option4")
        if not reconcile_ok:
            return self._paused("post-submit reconciliation failure", path="option4")

        # Pool one opens every leg concurrently.  The functions are pure fixture
        # work, but retaining the bounded pool makes the phase boundary explicit.
        events: list[str] = ["preflight_complete", "open_pool_started"]
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            opened = tuple(pool.map(self._open, items))
        events.append("open_pool_complete")

        open_refs: list[tuple[Option4FixtureLeg, str]] = []
        failed: list[str] = []
        ambiguous: list[str] = []
        for leg, result in zip(items, opened, strict=True):
            if result is FixtureOutcome.ACCEPTED:
                open_refs.append((leg, f"ref:{leg.client_order_id}"))
            elif result is FixtureOutcome.PARTIAL:
                failed.append(leg.client_order_id)
            elif result is FixtureOutcome.AMBIGUOUS:
                ambiguous.append(leg.client_order_id)
            else:
                failed.append(leg.client_order_id)
        if failed or ambiguous:
            events.append("open_failure_fail_closed")
            return Option4FixtureResult(
                path="option4",
                accepted=False,
                paused=bool(ambiguous),
                opened=tuple(leg.client_order_id for leg, _ref in open_refs),
                confirmed=(),
                failed=tuple(failed),
                ambiguous=tuple(ambiguous),
                reason=("ambiguous open" if ambiguous else "open rejected or partial"),
                events=tuple(events),
            )

        events.append("confirm_pool_started")
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            confirmations = tuple(pool.map(self._confirm, open_refs))
        events.append("confirm_pool_complete")
        confirmed: list[str] = []
        failed = []
        ambiguous = []
        for (leg, _ref), result in zip(open_refs, confirmations, strict=True):
            if result is FixtureOutcome.ACCEPTED:
                confirmed.append(leg.client_order_id)
            elif result is FixtureOutcome.AMBIGUOUS:
                ambiguous.append(leg.client_order_id)
            else:
                failed.append(leg.client_order_id)
        if failed or ambiguous:
            events.append("confirmation_failure_fail_closed")
            return Option4FixtureResult(
                path="option4",
                accepted=False,
                paused=bool(ambiguous),
                opened=tuple(leg.client_order_id for leg, _ref in open_refs),
                confirmed=tuple(confirmed),
                failed=tuple(failed),
                ambiguous=tuple(ambiguous),
                reason=("ambiguous confirmation" if ambiguous else "confirmation rejected"),
                events=tuple(events),
            )
        if not post_submit_reconcile_ok:
            events.append("post_submit_reconciliation_failed")
            return Option4FixtureResult(
                path="option4",
                accepted=False,
                paused=True,
                opened=tuple(leg.client_order_id for leg, _ref in open_refs),
                confirmed=tuple(confirmed),
                failed=(),
                ambiguous=(),
                reason="post-submit reconciliation failure",
                events=tuple(events),
            )
        events.append("option4_accepted")
        return Option4FixtureResult(
            path="option4",
            accepted=True,
            paused=False,
            opened=tuple(leg.client_order_id for leg, _ref in open_refs),
            confirmed=tuple(confirmed),
            failed=(),
            ambiguous=(),
            reason="all legs opened and confirmed",
            events=tuple(events),
        )

    @staticmethod
    def _open(leg: Option4FixtureLeg) -> FixtureOutcome:
        return leg.open_outcome

    @staticmethod
    def _confirm(item: tuple[Option4FixtureLeg, str]) -> FixtureOutcome:
        return item[0].confirm_outcome

    @staticmethod
    def _paused(reason: str, *, path: str) -> Option4FixtureResult:
        return Option4FixtureResult(
            path=path,
            accepted=False,
            paused=True,
            opened=(),
            confirmed=(),
            failed=(),
            ambiguous=(),
            reason=reason,
            events=("fail_closed_before_open",),
        )
