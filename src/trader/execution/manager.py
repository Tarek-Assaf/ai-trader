"""Deterministic order submission with durable at-most-once intent reservation."""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Protocol

from trader.execution.brokers.base import (
    BatchOrderError,
    BrokerAdapter,
    OrderReceipt,
    OrderRejected,
    OrderRequest,
    Position,
    is_transient_broker_error,
)
from trader.execution.control import (
    ControlMode,
    ControlSource,
    ControlUnavailable,
    ControlWriter,
)
from trader.execution.journal import ExecutionJournal, restored_order
from trader.risk.guardian import RiskDecision

LOGGER = logging.getLogger(__name__)


class Ownership(Protocol):
    def acquire(self) -> None: ...

    def check(self) -> None: ...


@dataclass(frozen=True, slots=True)
class BoundApproval:
    """Guardian decision bound to every immutable order field and cycle."""

    order: OrderRequest
    cycle_id: str
    decision: RiskDecision


BROKER_UNREACHABLE = "broker_unreachable"
_TRANSIENT_ATTEMPTS = 3
_TRANSIENT_RETRY_SECONDS = 2.0
_UNREACHABLE_RETRY_SECONDS = 15.0
_ACTIVITY_WINDOW = timedelta(hours=23)


def bounded_leg_cycle_id(cycle_id: str, leg: int) -> str:
    """Return a deterministic journal-safe id for a three-leg cycle."""
    suffix = f"-tp{leg}"
    if len(cycle_id) + len(suffix) <= 36:
        return f"{cycle_id}{suffix}"
    digest = hashlib.sha256(cycle_id.encode("utf-8")).hexdigest()[:8]
    prefix_length = 36 - len(suffix) - len(digest) - 1
    return f"{cycle_id[:prefix_length]}-{digest}{suffix}"


class ExecutionPaused(RuntimeError):
    """No entry is allowed until reconciliation and explicit recovery succeed."""


class LeaseLostBeforeRetry(ExecutionPaused):
    """A retry guard observed a specific lease loss before sending the retry."""

    def __init__(self, lease: str) -> None:
        self.lease = lease
        super().__init__(f"{lease} lease lost before broker retry")


class BrokerUnreachable(ExecutionPaused):
    """The broker could not be reached; entries wait and the pause clears itself."""


class OrderManager:
    """Sole application submission boundary; never retry reserved intents.

    Guardian evaluation happens here under its own Redis service lease. The
    callback must translate the supplied exact order into the deterministic
    Guardian inputs, using current reconciled account and sizing information.
    P&L checking is mandatory and exceptions pause execution before approval.
    """

    def __init__(
        self,
        broker: BrokerAdapter,
        journal: ExecutionJournal,
        execution_lease: Ownership,
        guardian_lease: Ownership,
        approve: Callable[[OrderRequest, str], BoundApproval],
        check_pnl: Callable[[Sequence[Position]], None],
        alert: Callable[[str], None],
        control_source: ControlSource,
        control_writer: ControlWriter,
        manage_positions: Callable[[Sequence[Position]], None],
        *,
        reconcile_interval_seconds: int = 5,
        startup_lease_wait_seconds: float = 0.0,
        staged_leg_submission: bool = False,
    ) -> None:
        if reconcile_interval_seconds <= 0:
            raise ValueError("reconciliation interval must be positive")
        if startup_lease_wait_seconds < 0:
            raise ValueError("startup lease wait must not be negative")
        self._broker = broker
        self._journal = journal
        self._execution_lease = execution_lease
        self._guardian_lease = guardian_lease
        self._approve = approve
        self._check_pnl = check_pnl
        self._alert = alert
        self._interval = timedelta(seconds=reconcile_interval_seconds)
        self._control_source = control_source
        self._control_writer = control_writer
        self._manage_positions = manage_positions
        self._last_reconcile: datetime | None = None
        self._positions: tuple[Position, ...] = ()
        self._paused = True
        self._started = False
        self._mutex = threading.RLock()
        self._kill_alerted = False
        self._external_pause_latched = False
        self._order_without_server_side_stop: bool | None = None
        self._startup_lease_wait = startup_lease_wait_seconds
        self._staged_leg_submission = staged_leg_submission
        self._shutdown_event = threading.Event()
        self._last_pause_alert: str | None = None
        self._unreachable_retry_at: datetime | None = None
        # Three-leg submissions share one broker preflight and one final
        # reconciliation.  The flag is only held while submit_batch() owns the
        # manager mutex, so ordinary single-order safety checks are unchanged.
        self._batch_submission = False
        self._alert_received_at: dict[str, float] = {}
        # A successful reconcile is a safe read snapshot until its interval
        # expires or this manager performs broker activity.  The next entry
        # must wait for any verification already scheduled for the previous
        # entry, so this shortcut cannot race a broker-state check.
        self._activity_since_reconcile = False
        self._activity_generation = 0
        self._activity_lock = threading.Lock()
        self._entry_reconcile_required = True
        self._has_submitted_entry = False
        self._post_submit_executor: ThreadPoolExecutor | None = None
        self._post_submit_future: Future[None] | None = None
        self._entry_reconcile_executor: ThreadPoolExecutor | None = None
        self._entry_reconcile_future: Future[bool] | None = None
        self._entry_reconcile_generation: int | None = None
        self._entry_reconcile_cycle_id: str | None = None

    @property
    def paused(self) -> bool:
        return self._paused

    @property
    def positions(self) -> tuple[Position, ...]:
        return self._positions

    @contextmanager
    def _timing_context(self, cycle_id: str, operation_class: str) -> Iterator[None]:
        """Propagate sanitized correlation fields when the broker supports them."""
        factory = getattr(self._broker, "timing_context", None)
        if callable(factory):
            with factory(cycle_id, operation_class):
                yield
        else:
            yield

    def _pause(self, reason: str) -> None:
        self._paused = True
        try:
            self._journal.save_pause(reason)
        except Exception:
            pass
        if reason == self._last_pause_alert:
            # The periodic tick re-reports a persistent fault; alert once per reason.
            return
        self._last_pause_alert = reason
        try:
            self._alert(reason)
        except Exception:
            # A broken notification channel cannot permit a new order.
            pass

    def _acquire_leases(self) -> None:
        """Take both leases, waiting out a previous process's unexpired lease."""
        deadline = time.monotonic() + self._startup_lease_wait
        while True:
            try:
                self._execution_lease.acquire()
                self._guardian_lease.acquire()
                return
            except Exception:
                if time.monotonic() >= deadline or self._shutdown_event.is_set():
                    raise
                # Wait without holding the mutex so a bar cycle is never blocked on us.
                self._shutdown_event.wait(1.0)

    def startup(self) -> None:
        self._shutdown_event.clear()
        try:
            self._acquire_leases()
        except Exception as exc:
            LOGGER.error("could not take the execution leases: %s: %s", type(exc).__name__, exc)
            with self._mutex:
                self._pause("execution_startup_failed")
            raise ExecutionPaused("execution startup failed") from None
        with self._mutex:
            self._last_pause_alert = None
            try:
                self._started = True
                mode = self._read_controls()
                if mode is ControlMode.KILL or self._journal.is_killed():
                    self._apply_controls()
                    return
                if not self.reconcile():
                    return
                mode = self._apply_controls()
                if mode is not ControlMode.RUN:
                    return
                if not self._journal.is_paused() and not self._journal.is_killed():
                    self._paused = False
            except Exception as exc:
                LOGGER.error("execution startup failed: %s: %s", type(exc).__name__, exc)
                self._pause("execution_startup_failed")
                raise ExecutionPaused("execution startup failed") from None

    def shutdown(self) -> None:
        """Stop accepting entries and hand both leases back for the next process."""
        self._shutdown_event.set()
        if self._entry_reconcile_executor is not None:
            self._entry_reconcile_executor.shutdown(wait=False, cancel_futures=True)
            self._entry_reconcile_executor = None
        with self._mutex:
            self._entry_reconcile_future = None
            self._entry_reconcile_generation = None
            self._entry_reconcile_cycle_id = None
            self._started = False
            self._paused = True
            for lease in (self._execution_lease, self._guardian_lease):
                release = getattr(lease, "release", None)
                if callable(release):
                    try:
                        release()
                    except Exception:
                        pass  # the lease simply expires on its own

    def reconcile(self) -> bool:
        """Poll broker truth and heal the read model; a mismatch stays paused.

        A broker that cannot be reached right now (network error, timeout, 429, 5xx) is tried a
        few times, then blocks entries under a pause that clears itself when the broker answers
        again. Every other failure still latches a pause that needs the owner's /resume.
        """
        with self._mutex:
            for attempt in range(1, _TRANSIENT_ATTEMPTS + 1):
                try:
                    healthy = self._reconcile_once()
                except Exception as exc:
                    transient = is_transient_broker_error(exc)
                    if (
                        transient
                        and attempt < _TRANSIENT_ATTEMPTS
                        and not self._shutdown_event.is_set()
                    ):
                        LOGGER.warning(
                            "broker reconciliation attempt %s of %s failed: %s: %s; retrying",
                            attempt,
                            _TRANSIENT_ATTEMPTS,
                            type(exc).__name__,
                            exc,
                        )
                        self._shutdown_event.wait(_TRANSIENT_RETRY_SECONDS)
                        continue
                    LOGGER.error(
                        "broker reconciliation failed: %s: %s",
                        type(exc).__name__,
                        exc,
                        exc_info=True,
                    )
                    if transient:
                        self._broker_unreachable()
                        return False
                    self._pause("broker_reconciliation_failed")
                    raise ExecutionPaused("reconciliation failed") from None
                if healthy:
                    self._broker_reachable()
                return healthy
            return False

    def _broker_unreachable(self) -> None:
        """Hold entries while the broker cannot be reached, without hiding a stronger pause."""
        self._unreachable_retry_at = datetime.now(UTC) + timedelta(
            seconds=_UNREACHABLE_RETRY_SECONDS
        )
        try:
            reason = self._journal.pause_reason()
        except Exception:
            reason = "unknown"
        if reason is None or reason == BROKER_UNREACHABLE:
            self._pause(BROKER_UNREACHABLE)
        else:
            self._paused = True

    def _broker_reachable(self) -> None:
        """The broker answered and matches the journal: lift only the self-clearing pause."""
        self._unreachable_retry_at = None
        try:
            if self._journal.pause_reason() != BROKER_UNREACHABLE or self._journal.is_killed():
                return
            self._journal.clear_pause()
        except Exception:
            return
        if self._started:
            self._paused = False
        self._last_pause_alert = None
        try:
            self._alert("broker_reachable_again")
        except Exception:
            pass

    def _reconcile_once(self) -> bool:
        """One poll of broker truth; raises on any failure, pauses on a mismatch."""
        with self._mutex:
            activity_generation = self._activity_generation_snapshot()
            self._execution_lease.check()
            self._guardian_lease.check()
            # Capital.com's positions and working-orders reads are independent HTTP
            # requests.  Run them concurrently only for adapters that explicitly
            # declare their client thread-safe; every other adapter keeps the old
            # sequential, conservative behavior.
            if bool(getattr(self._broker, "parallel_read_safe", False)):
                with ThreadPoolExecutor(max_workers=2, thread_name_prefix="broker-read") as pool:
                    positions_future = pool.submit(self._broker.get_positions)
                    working_orders_future = pool.submit(self._broker.get_open_orders)
                    positions = tuple(positions_future.result())
                    working_orders = working_orders_future.result()
            else:
                positions = tuple(self._broker.get_positions())
                working_orders = self._broker.get_open_orders()
            if len({position.deal_id for position in positions}) != len(positions):
                raise ValueError("duplicate broker deal ids")
            records = self._journal.records()
            recovered_unresolved = False
            if bool(getattr(self._broker, "auto_recover_exact_unresolved", False)):
                recovered_unresolved = self._recover_exact_unresolved(records, positions)
            # Refresh after any exact broker-snapshot recovery so the recovered
            # deal is included in the known-id map below.
            records = self._journal.records()
            known = {record["deal_id"]: record for record in records if record.get("deal_id")}
            mismatch = bool(working_orders)
            for position in positions:
                record = known.get(position.deal_id)
                if record is None:
                    mismatch = True
                    continue
                order = restored_order(record["execution_order"])
                safe_stop = position.stop_level is not None and (
                    position.stop_level >= order.stop_level
                    if order.direction.value == "BUY"
                    else position.stop_level <= order.stop_level
                )
                if (
                    position.epic != order.epic
                    or position.direction != order.direction
                    or position.size <= 0
                    or position.size > order.size
                    or not safe_stop
                ):
                    mismatch = True
            active_ids = {position.deal_id for position in positions}
            if any(record["execution_state"] in {"reserved", "ambiguous"} for record in records):
                # Position absence alone cannot prove an order was rejected.
                # Once an intent is older than the bounded recovery window,
                # however, a flat broker with no working order can safely
                # self-heal from cycle-specific closed activity (or from the
                # complete absence of attributable activity).  This is the
                # same evidence used by owner-authenticated recovery, but
                # remains fail-closed for fresh or ambiguous evidence.
                self._auto_resolve_stale_unresolved(records, positions, working_orders)
                records = self._journal.records()
            for record in records:
                state = record["execution_state"]
                if state in {"reserved", "ambiguous"}:
                    mismatch = True
                elif state == "submitted" and record["deal_id"] not in active_ids:
                    self._journal.mark(record["execution_order"]["client_order_id"], "closed")
            self._positions = positions
            self._check_pnl(positions)
            # A P&L latch is only valid while the current Riyadh-day/week
            # calculation still breaches.  Once the fresh calculation passes,
            # clear the stale P&L-only latch automatically; broker, reconciliation
            # and safety pauses remain untouched.
            if self._journal.pause_reason() in {
                "pnl_limit_daily",
                "pnl_limit_weekly",
                "pnl_limit_daily_and_weekly",
            }:
                self._journal.clear_pause()
                self._paused = False
            override_active = bool(
                getattr(self._check_pnl, "risk_override_active", lambda: False)()
            )
            if override_active and self._journal.pause_reason() in {
                "pnl_limit_daily",
                "pnl_limit_weekly",
                "pnl_limit_daily_and_weekly",
            }:
                # An owner-authenticated, time-limited paper/demo override may
                # clear only a P&L latch.  Reconciliation, broker and safety
                # pauses remain untouched and still require their own recovery.
                self._journal.clear_pause()
                self._paused = False
            self._last_reconcile = datetime.now(UTC)
            with self._activity_lock:
                self._activity_since_reconcile = self._activity_generation != activity_generation
            self._entry_reconcile_required = False
            if mismatch:
                self._pause("broker_state_mismatch")
            elif recovered_unresolved and self._journal.pause_reason() in {
                "broker_state_mismatch",
                "order_outcome_ambiguous",
            }:
                # An exact, unique broker snapshot now proves the prior
                # ambiguous leg; clear only this self-healing mismatch latch.
                self._journal.clear_pause()
                self._paused = False
            return not mismatch

    def _auto_resolve_stale_unresolved(
        self,
        records: Sequence[Mapping[str, object]],
        positions: Sequence[Position],
        working_orders: Sequence[object],
    ) -> bool:
        """Resolve one stale intent only when flat broker evidence is conclusive.

        A reserved/ambiguous row is never resolved while the account has any
        position or working order.  After fifteen minutes, an attributable
        accepted-and-closed activity sequence is marked ``closed``; an intent
        with no cycle-matching activity is marked ``rejected``.  Unparseable,
        recent, or partially matching activity remains paused for explicit
        operator review.  No broker request is sent and no kill/P&L latch is
        touched.
        """
        if positions or working_orders:
            return False
        now = datetime.now(UTC)
        eligible: list[tuple[Mapping[str, object], OrderRequest, datetime]] = []
        for record in records:
            if record.get("execution_state") not in {"reserved", "ambiguous"}:
                continue
            try:
                reserved_at = datetime.fromisoformat(str(record["reserved_at"]))
                execution_order = record["execution_order"]
                if not isinstance(execution_order, Mapping):
                    continue
                order = restored_order(execution_order)
            except (KeyError, TypeError, ValueError):
                continue
            if reserved_at.tzinfo is None:
                reserved_at = reserved_at.replace(tzinfo=UTC)
            if now - reserved_at < timedelta(minutes=15):
                continue
            eligible.append((record, order, reserved_at))
        if not eligible:
            return False

        activity = self._activity_since(
            min(item[2] for item in eligible),
            now,
        )
        resolved = False
        for record, order, _ in eligible:
            matching = tuple(
                item
                for item in activity
                if self._activity_matches_unresolved_item(record, order, item, max_age_seconds=None)
            )
            if matching and self._activity_confirms_closed(order, matching):
                self._journal.mark(
                    order.client_order_id,
                    "closed",
                    resolution_reason="auto: broker activity proof; no retry",
                )
                resolved = True
            elif not matching:
                self._journal.mark(
                    order.client_order_id,
                    "rejected",
                    resolution_reason=(
                        "auto: broker flat, no working order, and no cycle-matching "
                        "activity after 15 minutes; no retry"
                    ),
                )
                resolved = True
        return resolved

    def _reconcile_needed(self) -> bool:
        """Return whether an entry needs a fresh broker snapshot.

        A recent successful snapshot is sufficient only while this execution
        manager has not opened, closed, or changed a protected position since
        that snapshot.  The periodic ``tick`` still performs the normal
        reconciliation when the interval expires.
        """

        if (
            self._entry_reconcile_required
            or not self._has_submitted_entry
            or self._last_reconcile is None
            or self._activity_since_reconcile
        ):
            return True
        # A reserved or ambiguous intent is unresolved broker activity even if
        # the last position snapshot is fresh.  Never use the shortcut while
        # one exists; only reconciliation can prove whether it was accepted.
        try:
            if any(
                record.get("execution_state") in {"reserved", "ambiguous"}
                for record in self._journal.records()
            ):
                return True
        except Exception:
            # An unreadable journal is not a safe basis for skipping a broker
            # snapshot, so fail closed into the normal reconcile path.
            return True
        return datetime.now(UTC) - self._last_reconcile >= self._interval

    def note_broker_activity(self) -> None:
        """Invalidate the fresh-snapshot shortcut after broker-side activity.

        Position closes, partial closes, and stop changes are performed by the
        Tai runner rather than by this manager.  The runner calls this hook
        before each attempt, including failed or ambiguous attempts, so the
        next entry cannot rely on a snapshot that may already be stale.
        """

        # This hook is called immediately before and after slow broker I/O,
        # including the kill flatten path. It must never wait for a reconcile
        # that holds ``_mutex`` across broker reads.
        with self._activity_lock:
            self._activity_generation += 1
            self._activity_since_reconcile = True

    def _activity_generation_snapshot(self) -> int:
        with self._activity_lock:
            return self._activity_generation

    @contextmanager
    def _submission_lock(self) -> Iterator[None]:
        """Serialize entries without waiting on a verifier while holding ``_mutex``.

        A verifier must acquire the same mutex to reconcile.  Waiting on its
        future while holding the mutex therefore deadlocks, especially in the
        no-batch fallback where ``submit_batch`` delegates to ``submit``.
        Re-checking after acquiring the mutex also closes the check-then-lock
        race where a previous entry schedules verification between the initial
        check and this entry's lock acquisition.
        """

        while True:
            self._wait_for_post_submit_verification()
            self._mutex.acquire()
            if self._post_submit_future is None:
                break
            self._mutex.release()
        try:
            yield
        finally:
            self._mutex.release()

    def _wait_for_post_submit_verification(self) -> None:
        """Wait for the prior entry's off-path verification before a new one."""

        with self._mutex:
            future = self._post_submit_future
        if future is None:
            return
        try:
            future.result()
        finally:
            with self._mutex:
                if self._post_submit_future is future:
                    self._post_submit_future = None

    def start_entry_reconcile(self, cycle_id: str) -> None:
        """Start the optional entry snapshot while TradingView work is prepared.

        The staged path is an explicit demo-only optimization.  The future is
        deliberately separate from post-submit verification so a snapshot can
        overlap signal parsing/sizing without ever allowing a stale snapshot to
        authorize an entry.
        """

        if not self._staged_leg_submission:
            return
        with self._mutex:
            if not self._started or self._paused:
                return
            existing = self._entry_reconcile_future
            if existing is not None and not existing.done():
                return
            if self._entry_reconcile_executor is None:
                self._entry_reconcile_executor = ThreadPoolExecutor(
                    max_workers=1, thread_name_prefix="entry-reconcile"
                )
            generation = self._activity_generation_snapshot()
            self._entry_reconcile_generation = generation
            self._entry_reconcile_cycle_id = cycle_id
            self._entry_reconcile_future = self._entry_reconcile_executor.submit(self.reconcile)
            LOGGER.info("entry reconcile started cycle_id=%s", cycle_id)

    def _await_entry_reconcile(self, cycle_id: str | None = None) -> bool:
        """Wait for an overlapped snapshot and reject it if broker activity raced it."""

        if not self._staged_leg_submission:
            return True
        with self._mutex:
            future = self._entry_reconcile_future
            generation = self._entry_reconcile_generation
            future_cycle_id = self._entry_reconcile_cycle_id
        if future is None:
            # A signal can arrive before the optional overlap is started.  Do
            # not treat that as a free pass: run the same fresh-snapshot path
            # used by a normal entry.
            if self._reconcile_needed() and not self.reconcile():
                if self._unreachable_retry_at is not None:
                    raise BrokerUnreachable("broker unreachable; entry skipped")
                return False
            return True
        try:
            healthy = bool(future.result())
        except Exception as exc:  # pragma: no cover - reconcile records the pause
            LOGGER.error("entry reconcile failed before submit: %s: %s", type(exc).__name__, exc)
            healthy = False
        with self._mutex:
            if self._entry_reconcile_future is future:
                self._entry_reconcile_future = None
                self._entry_reconcile_generation = None
                self._entry_reconcile_cycle_id = None
        if not healthy:
            if self._unreachable_retry_at is not None:
                raise BrokerUnreachable("broker unreachable; entry skipped")
            return False
        if cycle_id is not None and future_cycle_id != cycle_id:
            # A snapshot from an older alert cannot authorize this one.  Drain
            # it, then take a fresh synchronous snapshot for this cycle.
            fresh = self.reconcile()
            if not fresh and self._unreachable_retry_at is not None:
                raise BrokerUnreachable("broker unreachable; entry skipped")
            return fresh
        with self._activity_lock:
            raced = generation is not None and self._activity_generation != generation
        if raced:
            # A close/stop/order happened while the snapshot was in flight; a
            # fresh synchronous reconcile is mandatory before any leg is sent.
            fresh = self.reconcile()
            if not fresh and self._unreachable_retry_at is not None:
                raise BrokerUnreachable("broker unreachable; entry skipped")
            return fresh
        return True

    def _run_post_submit_verification(self) -> None:
        started = time.perf_counter()
        try:
            self.reconcile()
        except Exception as exc:
            # Reconciliation owns the pause/alert decision.  Keep this worker
            # from surfacing a second exception on the signal path; the next
            # entry observes the durable pause and is refused safely.
            LOGGER.error("post-submit verification failed: %s: %s", type(exc).__name__, exc)
        finally:
            LOGGER.info(
                "post-submit verification cycle completed duration_ms=%.1f",
                (time.perf_counter() - started) * 1000,
            )

    def _schedule_post_submit_verification(self) -> None:
        """Verify broker state after returning the receipt to the signal path."""

        if self._post_submit_executor is None:
            self._post_submit_executor = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="post-submit-reconcile"
            )
        self._post_submit_future = self._post_submit_executor.submit(
            self._run_post_submit_verification
        )

    def _recover_exact_unresolved(
        self, records: Sequence[Mapping[str, object]], positions: Sequence[Position]
    ) -> bool:
        """Adopt unresolved intents only when broker truth is uniquely exact.

        This never sends a request.  It closes the gap where Capital.com accepts
        a position but its confirmation endpoint returns 404, leaving a durable
        ambiguous intent and a stale pause after restart.
        """
        candidates: list[tuple[OrderRequest, tuple[Position, ...]]] = []
        claims: dict[str, int] = {}
        recovered = False
        for record in records:
            if record.get("execution_state") not in {"reserved", "ambiguous"}:
                continue
            raw_order = record.get("execution_order")
            if not isinstance(raw_order, Mapping):
                continue
            try:
                order = restored_order(raw_order)
            except Exception:
                continue
            matches = tuple(
                position
                for position in positions
                if (
                    position.epic == order.epic
                    and position.direction is order.direction
                    and position.size == order.size
                    and position.stop_level == order.stop_level
                    and position.profit_level == order.profit_level
                )
            )
            candidates.append((order, matches))
            if len(matches) == 1:
                claims[matches[0].deal_id] = claims.get(matches[0].deal_id, 0) + 1
        for order, matches in candidates:
            if len(matches) != 1 or claims.get(matches[0].deal_id) != 1:
                continue
            cycle_id = order.client_order_id
            self._journal.mark(
                cycle_id,
                "submitted",
                deal_id=matches[0].deal_id,
                resolution_reason="exact broker position matched unresolved intent; no retry",
            )
            recovered = True
        return recovered

    def tick(self) -> None:
        """Check emergency controls and service open positions on every loop."""
        with self._mutex:
            try:
                self._execution_lease.check()
            except Exception:
                self._pause("execution_lease_lost")
                return
            mode = self._apply_controls()
            if mode is ControlMode.KILL:
                return
            try:
                # The injected routine may manage existing stops but must not create entries.
                activity_changed = self._manage_positions(self._positions)
                if activity_changed is True:
                    self.note_broker_activity()
            except Exception:
                self._pause("position_management_failed")
                return
            now = datetime.now(UTC)
            retry_at = self._unreachable_retry_at
            retry_due = retry_at is not None
            if retry_at is not None and now < retry_at:
                return
            if (
                retry_due
                or self._last_reconcile is None
                or now - self._last_reconcile >= self._interval
            ):
                self.reconcile()

    def resume(self) -> None:
        """Explicit owner recovery after controls clear and broker state is safe."""
        with self._mutex:
            if not self._started:
                raise ExecutionPaused("execution has not started")
            try:
                self._execution_lease.check()
                self._guardian_lease.check()
            except Exception:
                self._pause("execution_resume_lease_check_failed")
                raise ExecutionPaused("execution lease is unavailable") from None
            if self._control_writer is not None:
                try:
                    self._control_writer.set(ControlMode.RUN)
                except Exception:
                    raise ExecutionPaused("control source could not be cleared") from None
            mode = self._read_controls()
            if mode is not ControlMode.RUN:
                raise ExecutionPaused("an external pause or kill trigger is still active")
            was_killed = self._journal.is_killed()
            if was_killed and not self._flatten_everything():
                raise ExecutionPaused("kill is latched until all broker orders are closed")
            # A resume is an owner-authenticated recovery action.  Give it one
            # bounded chance to reconcile intents left in ``reserved`` or
            # ``ambiguous`` after a lost broker response.  The normal polling
            # path remains fail-closed; only this explicit resume path may
            # resolve an intent as rejected, and only after positions,
            # working orders, and cycle-matching broker activity are absent.
            self._resolve_unresolved_for_owner_resume()
            if not self.reconcile():
                reason = self._journal.pause_reason() or "broker state is unresolved"
                raise ExecutionPaused(f"resume blocked: {reason}")
            if was_killed:
                self._journal.clear_kill()
            self._journal.clear_pause()
            self._paused = False
            self._external_pause_latched = False
            self._last_pause_alert = None
            self._kill_alerted = False

    def _resolve_unresolved_for_owner_resume(self) -> None:
        """Resolve only provably orphaned intents during explicit owner resume.

        A lost confirmation must never be retried automatically.  If the fresh
        broker snapshot is flat, there are no working orders, and the activity
        history contains no event attributable to the unresolved cycle, the
        owner has supplied the final recovery authorization by invoking
        ``/resume``.  We journal the intent as rejected (without sending an
        order) so the next reconciliation can clear the stale mismatch latch.
        Any attributable activity remains unresolved and therefore keeps the
        account paused.
        """
        records = tuple(
            record
            for record in self._journal.records()
            if record.get("execution_state") in {"reserved", "ambiguous"}
        )
        if not records:
            return

        positions = tuple(self._broker.get_positions())
        working_orders = tuple(self._broker.get_open_orders())
        if positions or working_orders:
            # Let the regular reconcile path adopt exact positions or report
            # the concrete broker mismatch.  Never infer rejection while the
            # account has any exposure or pending order.
            return

        starts: list[datetime] = []
        for record in records:
            try:
                starts.append(datetime.fromisoformat(str(record["reserved_at"])))
            except (KeyError, TypeError, ValueError):
                # A malformed intent is not safe to auto-resolve.
                return
        activity = self._activity_since(min(starts), datetime.now(UTC))
        for record in records:
            raw_order = record.get("execution_order")
            if not isinstance(raw_order, Mapping):
                return
            try:
                order = restored_order(raw_order)
            except (KeyError, TypeError, ValueError):
                return
            if self._activity_matches_unresolved_order(record, order, activity):
                # Activity that could belong to this cycle is evidence of a
                # broker outcome, not proof of rejection.  Keep the latch.
                continue
            self._journal.mark(
                order.client_order_id,
                "rejected",
                resolution_reason=(
                    "owner-authenticated resume verified no broker position, "
                    "working order, or cycle-matching activity; no retry"
                ),
            )

    @classmethod
    def _activity_matches_unresolved_order(
        cls,
        record: Mapping[str, object],
        order: OrderRequest,
        activity: Sequence[Mapping[str, object]],
    ) -> bool:
        """Return true only for activity plausibly attributable to this intent.

        Capital.com history rows vary by endpoint version.  Prefer explicit
        deal/client references; fall back to epic, side, size and a nearby
        timestamp only when all are present.  An unrelated same-epic event must
        not prevent an owner from recovering an account-level stale latch.
        """
        try:
            reserved_at = datetime.fromisoformat(str(record["reserved_at"]))
        except (KeyError, TypeError, ValueError):
            return True
        for item in activity:
            if cls._activity_matches_unresolved_item(record, order, item, reserved_at):
                return True
        return False

    @classmethod
    def _activity_matches_unresolved_item(
        cls,
        record: Mapping[str, object],
        order: OrderRequest,
        item: Mapping[str, object],
        reserved_at: datetime | None = None,
        max_age_seconds: float | None = 300,
    ) -> bool:
        """Return whether one broker activity row can belong to this intent."""
        if not isinstance(item, Mapping):
            return False
        expected_ids = {
            str(value).strip()
            for value in (record.get("deal_id"), order.client_order_id)
            if value is not None and str(value).strip()
        }
        if cls._activity_identifiers(item) & expected_ids:
            return True
        epic = item.get("epic")
        market = item.get("market")
        if epic is None and isinstance(market, Mapping):
            epic = market.get("epic")
        if str(epic or "").strip() != order.epic:
            return False
        direction = cls._activity_direction(item)
        if direction is None or direction != order.direction.value:
            return False
        size = cls._activity_size(item)
        if size is None or size != order.size:
            return False
        if reserved_at is None:
            try:
                reserved_at = datetime.fromisoformat(str(record["reserved_at"]))
            except (KeyError, TypeError, ValueError):
                return False
        timestamp = cls._activity_timestamp(item)
        if timestamp is None:
            return False
        age = (timestamp - reserved_at).total_seconds()
        if max_age_seconds is None:
            return age >= -300
        return abs(age) <= max_age_seconds

    @staticmethod
    def _activity_identifiers(item: Mapping[str, object]) -> set[str]:
        names = (
            "dealId",
            "deal_id",
            "orderId",
            "order_id",
            "clientOrderId",
            "client_order_id",
            "dealReference",
            "deal_reference",
            "reference",
        )
        values: set[str] = set()
        for name in names:
            value = item.get(name)
            if isinstance(value, str) and value.strip():
                values.add(value.strip())
        return values

    @staticmethod
    def _activity_direction(item: Mapping[str, object]) -> str | None:
        for name in ("direction", "side", "dealDirection", "positionDirection"):
            value = item.get(name)
            if isinstance(value, str) and value.upper() in {"BUY", "SELL"}:
                return value.upper()
        return None

    @staticmethod
    def _activity_size(item: Mapping[str, object]) -> Decimal | None:
        for name in ("size", "quantity", "dealSize", "filledSize"):
            value = item.get(name)
            if value is None or isinstance(value, bool):
                continue
            try:
                parsed = Decimal(str(value))
            except (InvalidOperation, ValueError):
                continue
            if parsed.is_finite() and parsed > 0:
                return parsed
        return None

    @staticmethod
    def _activity_timestamp(item: Mapping[str, object]) -> datetime | None:
        for name in ("timestamp", "date", "createdDate", "activityDate", "time"):
            value = item.get(name)
            if isinstance(value, datetime):
                return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
            if isinstance(value, str) and value.strip():
                try:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    continue
                return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
        return None

    def _read_controls(self) -> ControlMode:
        if self._control_source is None:
            return ControlMode.RUN
        try:
            return self._control_source.read()
        except ControlUnavailable:
            self._pause("execution_control_unavailable")
            return ControlMode.PAUSE
        except Exception:
            self._pause("execution_control_unavailable")
            return ControlMode.PAUSE

    def _apply_controls(self) -> ControlMode:
        """Latch external controls; kill repeatedly attempts to flatten broker state."""
        mode = self._read_controls()
        if mode is ControlMode.RESUME:
            try:
                self.resume()
            except ExecutionPaused:
                try:
                    return ControlMode.KILL if self._journal.is_killed() else ControlMode.PAUSE
                except Exception:
                    return ControlMode.PAUSE
            return ControlMode.RUN
        try:
            killed = self._journal.is_killed()
        except Exception:
            self._pause("execution_control_state_unavailable")
            return ControlMode.PAUSE
        if mode is ControlMode.KILL or killed:
            try:
                if not killed:
                    self._journal.save_kill("external_kill")
                if not self._journal.is_paused():
                    self._journal.save_pause("external_kill")
            except Exception:
                self._paused = True
                try:
                    self._alert("execution_kill_persistence_failed")
                except Exception:
                    pass
            self._paused = True
            if not self._kill_alerted:
                try:
                    self._alert("execution_kill_latched")
                except Exception:
                    pass
                self._kill_alerted = True
            self._flatten_everything()
            return ControlMode.KILL
        if mode is ControlMode.PAUSE:
            if not self._external_pause_latched:
                self._pause("external_pause")
                self._external_pause_latched = True
            else:
                self._paused = True
            return ControlMode.PAUSE
        return ControlMode.RUN

    def _flatten_everything(self) -> bool:
        """Attempt every close/cancel, then verify no broker exposure remains."""
        complete = True
        try:
            positions = tuple(self._broker.get_positions())
        except Exception:
            positions = ()
            complete = False
        for position in positions:
            try:
                self.note_broker_activity()
                self._broker.close_position(position.deal_id)
            except Exception:
                complete = False
            finally:
                self.note_broker_activity()
        try:
            working_orders = tuple(self._broker.get_open_orders())
        except Exception:
            working_orders = ()
            complete = False
        for order in working_orders:
            deal_id = self._working_order_id(order)
            if deal_id is None:
                complete = False
                continue
            try:
                self.note_broker_activity()
                self._broker.cancel_working_order(deal_id)
            except Exception:
                complete = False
            finally:
                self.note_broker_activity()
        try:
            remaining_positions = tuple(self._broker.get_positions())
            remaining_orders = tuple(self._broker.get_open_orders())
            self._positions = remaining_positions
            complete = complete and not remaining_positions and not remaining_orders
        except Exception:
            complete = False
        if not complete:
            try:
                self._alert("execution_kill_flatten_incomplete")
            except Exception:
                pass
        return complete

    @staticmethod
    def _working_order_id(order: object) -> str | None:
        if not isinstance(order, Mapping):
            return None
        data = order.get("workingOrderData")
        if isinstance(data, Mapping):
            value = data.get("dealId")
        else:
            value = order.get("deal_id")
        return value.strip() if isinstance(value, str) and value.strip() else None

    def resolve_intent(
        self,
        cycle_id: str,
        outcome: str,
        *,
        deal_id: str | None = None,
        reason: str,
    ) -> None:
        """Operator control-plane recovery; never send or release a reservation.

        Without a broker deal reference, rejection requires an entirely empty
        position and activity result over the reservation interval. This is
        conservative: unrelated activity requires further operator investigation.
        No agent/LLM tool may expose this method.
        """
        with self._mutex:
            if not self._paused or not reason.strip():
                raise ExecutionPaused("resolution requires a pause and operator reason")
            try:
                self._execution_lease.check()
                self._guardian_lease.check()
                record = self._journal.get(cycle_id)
                if record is None or record["execution_state"] not in {"reserved", "ambiguous"}:
                    raise ValueError("intent is not unresolved")
                order = restored_order(record["execution_order"])
                positions = tuple(self._broker.get_positions())
                start = datetime.fromisoformat(record["reserved_at"])
                activity = self._activity_since(start, datetime.now(UTC))
                if outcome == "matched":
                    matches = [p for p in positions if p.deal_id == deal_id]
                    if len(matches) != 1:
                        raise ValueError("broker position is absent or duplicated")
                    position = matches[0]
                    if (
                        position.epic != order.epic
                        or position.direction != order.direction
                        or position.size != order.size
                        or position.stop_level != order.stop_level
                    ):
                        raise ValueError("position does not match reserved intent")
                    state = "submitted"
                elif outcome == "closed":
                    if deal_id is not None or positions or self._broker.get_open_orders():
                        raise ValueError("broker exposure remains")
                    if not self._activity_confirms_closed(order, activity):
                        raise ValueError("broker activity does not prove acceptance and closure")
                    state = "closed"
                elif outcome == "rejected":
                    if deal_id is not None or positions or activity:
                        raise ValueError("broker evidence does not prove rejection")
                    state = "rejected"
                else:
                    raise ValueError("unsupported resolution outcome")
                self._journal.mark(cycle_id, state, deal_id=deal_id, resolution_reason=reason)
                self._alert("operator_intent_resolved")
            except Exception:
                self._pause("operator_intent_resolution_failed")
                raise ExecutionPaused("operator resolution failed") from None

    @staticmethod
    def _activity_confirms_closed(
        order: OrderRequest, activity: Sequence[Mapping[str, object]]
    ) -> bool:
        """Require broker evidence of this epic being accepted and later closed."""
        accepted_statuses = {"ACCEPTED", "EXECUTED", "OPENED"}
        closed_statuses = {"CLOSED", "COMPLETED"}
        accepted_types = {"POSITION", "WORKING_ORDER", "ORDER"}
        accepted_actions = {
            "OPENED",
            "CLOSED",
            "REDUCED",
            "TAKE_PROFIT",
            "STOP_LOSS",
            # Capital.com's history/activity endpoint abbreviates stop-loss
            # closures as ``SL``. Treat it as closure evidence only; acceptance
            # still must be proven by a distinct accepted/opened activity.
            "SL",
        }
        seen_acceptance = False
        seen_close = False
        for item in activity:
            epic = item.get("epic")
            market = item.get("market")
            if epic is None and isinstance(market, Mapping):
                epic = market.get("epic")
            if epic != order.epic:
                continue
            kind = str(
                item.get("type") or item.get("activityType") or item.get("kind") or ""
            ).upper()
            status = str(item.get("status") or "").upper()
            action = str(item.get("action") or item.get("source") or "").upper()
            if kind in accepted_types and status in accepted_statuses:
                seen_acceptance = True
            if status in closed_statuses or action in {
                "CLOSED",
                "REDUCED",
                "TAKE_PROFIT",
                "STOP_LOSS",
                "TP",
                "STOP",
            }:
                seen_close = True
            if action == "OPENED":
                seen_acceptance = True
            elif action in accepted_actions:
                seen_close = True
        return seen_acceptance and seen_close

    def _activity_since(self, start: datetime, end: datetime) -> Sequence[Mapping[str, object]]:
        """Read activity in bounded windows accepted by every broker adapter.

        Capital.com limits a history/activity request to one day. An ambiguous
        intent can legitimately remain paused longer than that, so resolving it
        must walk the interval without weakening the requirement that *all*
        activity be absent. A 23-hour window leaves room for timestamp and
        rounding differences at the broker boundary.
        """
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            return ()
        activity: list[Mapping[str, object]] = []
        cursor = start
        while cursor < end:
            window_end = min(cursor + _ACTIVITY_WINDOW, end)
            activity.extend(self._broker.get_activity(cursor, window_end))
            cursor = window_end
        return activity

    def set_alert_received_at(self, cycle_id: str, received_at: float) -> None:
        """Attach the webhook monotonic receipt time to an execution cycle."""
        if not isinstance(received_at, int | float) or received_at <= 0:
            return
        with self._mutex:
            self._alert_received_at[cycle_id] = float(received_at)

    @staticmethod
    def _since_alert(received_at: float | None) -> str:
        if received_at is None:
            return "na"
        return f"{(time.monotonic() - received_at) * 1000:.1f}"

    def _latched_pause_reason(self) -> str:
        """Return the durable pause cause without allowing a read failure to trade."""
        try:
            reason = self._journal.pause_reason()
        except Exception:
            reason = None
        if isinstance(reason, str) and reason.strip():
            return f"entries are paused: {reason.strip()}"
        return "entries are paused"

    def submit(self, cycle_id: str, order: OrderRequest) -> OrderReceipt | None:
        if not self._await_entry_reconcile(cycle_id):
            raise ExecutionPaused("broker state mismatch")
        with self._submission_lock():
            submit_started = time.perf_counter()
            self._order_without_server_side_stop = order.stop_level is None
            alert_received_at = self._alert_received_at.pop(cycle_id, None)
            if not self._started:
                raise ExecutionPaused("execution has not started")
            mode = self._apply_controls()
            if mode is not ControlMode.RUN:
                raise ExecutionPaused("external pause or kill is active")
            if not self._started or self._paused:
                if self._unreachable_retry_at is not None:
                    raise BrokerUnreachable("broker unreachable; entry skipped")
                raise ExecutionPaused(self._latched_pause_reason())
            try:
                self._execution_lease.check()
                reconcile_started = time.perf_counter()
                if not self._batch_submission and self._reconcile_needed():
                    if not self.reconcile():
                        if self._unreachable_retry_at is not None:
                            raise BrokerUnreachable("broker unreachable; entry skipped")
                        raise ExecutionPaused("broker state mismatch")
                elif not self._batch_submission:
                    # P&L is a safety check, not a broker-state read; it is
                    # never skipped by the latency shortcut.
                    self._check_pnl(self._positions)
                preflight_reconcile_done = time.perf_counter()
                guardian_started = time.perf_counter()
                self._guardian_lease.check()
                approval = self._approve(order, cycle_id)
                decision = approval.decision
                if (
                    approval.order != order
                    or approval.cycle_id != cycle_id
                    or not decision.approved
                    or not decision.audit_written
                    or decision.halt_system
                    or decision.approved_size != order.size
                ):
                    raise ExecutionPaused("exact-order Guardian approval is required")
                guardian_done = time.perf_counter()
                reservation_started = time.perf_counter()
                if not self._journal.reserve(cycle_id, order):
                    return None
                reserved_done = time.perf_counter()
                self._execution_lease.check()
                self._guardian_lease.check()
            except BrokerUnreachable:
                raise
            except Exception:
                self._pause("entry_preflight_failed")
                raise ExecutionPaused("entry preflight failed") from None
            mode = self._apply_controls()
            if mode is not ControlMode.RUN:
                try:
                    self._journal.mark(cycle_id, "rejected")
                except Exception:
                    self._pause("control_blocked_order_persistence_failed")
                raise ExecutionPaused("control activated before broker submission")
            try:
                with self._timing_context(cycle_id, "entry"):
                    if self._batch_submission:
                        place_order = getattr(
                            self._broker, "place_order_batch", self._broker.place_order
                        )
                        receipt = place_order(order)
                    else:
                        receipt = self._broker.place_order(order)
                broker_done = time.perf_counter()
                receipt_validation_started = broker_done
                if (
                    receipt.client_order_id != order.client_order_id
                    or receipt.deal_id != receipt.position.deal_id
                    or receipt.position.epic != order.epic
                    or receipt.position.direction != order.direction
                    or receipt.position.size != order.size
                    or receipt.position.stop_level != order.stop_level
                ):
                    raise ValueError("broker receipt mismatch")
                receipt_validated = time.perf_counter()
                journal_started = receipt_validated
                self._journal.mark(cycle_id, "submitted", deal_id=receipt.deal_id)
                journal_done = time.perf_counter()
                self.note_broker_activity()
                self._has_submitted_entry = True
                self._positions = tuple(
                    position
                    for position in self._positions
                    if position.deal_id != receipt.position.deal_id
                ) + (receipt.position,)
                post_reconcile_started = time.perf_counter()
                if not self._batch_submission:
                    self._schedule_post_submit_verification()
                post_reconcile_done = time.perf_counter()
                submit_done = time.perf_counter()
                LOGGER.info(
                    "order submit timing cycle_id=%s client_order_id=%s "
                    "operation_class=entry reconcile_ms=%.1f guardian_ms=%.1f "
                    "reservation_ms=%.1f broker_ms=%.1f receipt_validation_ms=%.1f "
                    "journal_ms=%.1f verification_schedule_ms=%.1f total_ms=%.1f "
                    "alert_to_entry_ms=%s",
                    cycle_id,
                    order.client_order_id,
                    (preflight_reconcile_done - reconcile_started) * 1000,
                    (guardian_done - guardian_started) * 1000,
                    (reserved_done - reservation_started) * 1000,
                    (broker_done - reserved_done) * 1000,
                    (receipt_validated - receipt_validation_started) * 1000,
                    (journal_done - journal_started) * 1000,
                    (post_reconcile_done - post_reconcile_started) * 1000,
                    (submit_done - submit_started) * 1000,
                    self._since_alert(alert_received_at),
                )
            except OrderRejected as exc:
                # The broker refused the request, so there is nothing to reconcile and nothing
                # to hold the whole bot for: record it, tell the owner, keep running.
                LOGGER.error("order refused by the broker: %s", exc)
                try:
                    self._journal.mark(cycle_id, "rejected")
                except Exception:
                    self._pause("rejected_order_persistence_failed")
                try:
                    self._alert("order_rejected_by_broker")
                except Exception:
                    pass
                raise ExecutionPaused(str(exc)) from None
            except Exception as exc:
                LOGGER.error(
                    "order outcome ambiguous: %s: %s", type(exc).__name__, exc, exc_info=True
                )
                self._pause("order_outcome_ambiguous")
                try:
                    self._journal.mark(cycle_id, "ambiguous")
                except Exception:
                    pass
                if not self._batch_submission:
                    try:
                        self.reconcile()
                    except Exception:
                        pass
                # A kill may have latched while the broker call was in
                # flight.  Re-read controls before returning the ambiguous
                # outcome so the accepted position is flattened immediately.
                try:
                    self._apply_controls()
                except Exception:
                    LOGGER.exception("control check after ambiguous order failed")
                raise ExecutionPaused(
                    "order outcome requires reconciliation; do not retry"
                ) from None
            mode = self._apply_controls()
            if mode is ControlMode.KILL:
                raise ExecutionPaused("kill activated during order submission")
            return receipt

    def _prepare_batch_leg(self, cycle_id: str, order: OrderRequest) -> bool:
        """Run the exact-order checks and reserve one staged leg."""

        self._order_without_server_side_stop = order.stop_level is None
        self._execution_lease.check()
        self._guardian_lease.check()
        approval = self._approve(order, cycle_id)
        decision = approval.decision
        if (
            approval.order != order
            or approval.cycle_id != cycle_id
            or not decision.approved
            or not decision.audit_written
            or decision.halt_system
            or decision.approved_size != order.size
        ):
            raise ExecutionPaused("exact-order Guardian approval is required")
        reserved = self._journal.reserve(cycle_id, order)
        self._execution_lease.check()
        self._guardian_lease.check()
        return reserved

    def _require_batch_retry_controls(self) -> None:
        """Keep a bounded broker retry behind the live control and lease checks."""

        if self._apply_controls() is not ControlMode.RUN or self._paused:
            raise ExecutionPaused("control activated before broker retry")
        try:
            self._execution_lease.check()
        except Exception as exc:
            raise LeaseLostBeforeRetry("execution") from exc
        try:
            self._guardian_lease.check()
        except Exception as exc:
            raise LeaseLostBeforeRetry("guardian") from exc

    def _place_batch_leg(
        self, cycle_id: str, order: OrderRequest, *, retry_refusal: bool = False
    ) -> OrderReceipt:
        """Place and validate one already-reserved leg without a second reconcile."""

        place = getattr(self._broker, "place_order_batch", None)
        if not callable(place):
            place = self._broker.place_order
        LOGGER.info(
            "capital batch leg dispatch timing cycle_id=%s client_order_id=%s "
            "operation_class=%s thread=%s dispatch_start_ms=%.1f",
            cycle_id,
            order.client_order_id,
            "retry" if retry_refusal else "entry",
            threading.current_thread().name,
            time.time() * 1000,
        )
        attempts = 2 if retry_refusal else 1
        for attempt in range(attempts):
            try:
                wire_order = (
                    order
                    if attempt == 0
                    else replace(
                        order,
                        client_order_id=bounded_leg_cycle_id(order.client_order_id, 99),
                    )
                )
                with self._timing_context(cycle_id, "retry" if attempt else "entry"):
                    receipt = place(wire_order)
                if wire_order is not order:
                    receipt = replace(receipt, client_order_id=order.client_order_id)
                break
            except OrderRejected:
                if attempt + 1 >= attempts:
                    raise
                self._execution_lease.check()
                self._guardian_lease.check()
        if (
            receipt.client_order_id != order.client_order_id
            or receipt.deal_id != receipt.position.deal_id
            or receipt.position.epic != order.epic
            or receipt.position.direction != order.direction
            or receipt.position.size != order.size
            or receipt.position.stop_level != order.stop_level
        ):
            raise ValueError("broker receipt mismatch")
        self._journal.mark(cycle_id, "submitted", deal_id=receipt.deal_id)
        return receipt

    def _reject_reserved_legs(
        self,
        cycle_id: str,
        prepared: Sequence[tuple[int, OrderRequest]],
        reason: str,
    ) -> None:
        """Close reservations for staged legs that were never sent."""

        for index, _order in prepared:
            leg_cycle = bounded_leg_cycle_id(cycle_id, index)
            record = self._journal.get(leg_cycle)
            if record is not None and record.get("execution_state") == "reserved":
                self._journal.mark(
                    leg_cycle,
                    "rejected",
                    resolution_reason=reason,
                )

    def _submit_staged_batch(
        self,
        cycle_id: str,
        orders: Sequence[OrderRequest],
        *,
        alert_received_at: float | None,
        batch_started: float,
    ) -> Sequence[OrderReceipt | None]:
        """Submit leg 1, then overlap only legs 2 and 3 behind an opt-in flag."""

        started = time.perf_counter()
        self._batch_submission = True
        receipts: list[OrderReceipt | None] = [None, None, None]
        try:
            first = orders[0]
            if not self._prepare_batch_leg(bounded_leg_cycle_id(cycle_id, 1), first):
                return tuple(receipts)
            try:
                receipts[0] = self._place_batch_leg(bounded_leg_cycle_id(cycle_id, 1), first)
            except OrderRejected as exc:
                self._journal.mark(first.client_order_id, "rejected", resolution_reason=str(exc))
                self._alert("order_rejected_by_broker")
                raise ExecutionPaused(str(exc)) from None
            except Exception as exc:
                self._pause("order_outcome_ambiguous")
                self._journal.mark(
                    first.client_order_id,
                    "ambiguous",
                    resolution_reason="staged leg 1 outcome is ambiguous",
                )
                try:
                    self.reconcile()
                except Exception:
                    pass
                try:
                    self._apply_controls()
                except Exception:
                    LOGGER.exception("control check after ambiguous staged leg failed")
                raise ExecutionPaused(
                    "order outcome requires reconciliation; do not retry"
                ) from exc
            leg1_finished = time.perf_counter()

            # Both sibling legs are approved and reserved before either is sent,
            # so a Guardian/lease failure never sends only one sibling.
            prepared: list[tuple[int, OrderRequest]] = []
            try:
                for index, order in enumerate(orders[1:], start=2):
                    if self._prepare_batch_leg(bounded_leg_cycle_id(cycle_id, index), order):
                        prepared.append((index, order))
            except Exception:
                self._reject_reserved_legs(
                    cycle_id,
                    tuple(enumerate(orders[1:], start=2)),
                    "staged sibling preflight failed",
                )
                self._pause("entry_preflight_failed")
                try:
                    self.reconcile()
                except Exception:
                    pass
                raise ExecutionPaused("entry preflight failed") from None

            self._execution_lease.check()
            self._guardian_lease.check()
            if self._apply_controls() is not ControlMode.RUN:
                self._reject_reserved_legs(
                    cycle_id, prepared, "control activated before broker submission"
                )
                raise ExecutionPaused("control activated before broker submission")
            with ThreadPoolExecutor(max_workers=2, thread_name_prefix="staged-leg") as pool:
                siblings_started = time.perf_counter()
                futures = {
                    index: pool.submit(
                        self._place_batch_leg,
                        bounded_leg_cycle_id(cycle_id, index),
                        order,
                        retry_refusal=True,
                    )
                    for index, order in prepared
                }
                definite_failures: list[tuple[int, OrderRequest, Exception]] = []
                ambiguous: list[tuple[int, OrderRequest, Exception]] = []
                for index, order in prepared:
                    try:
                        receipts[index - 1] = futures[index].result()
                    except OrderRejected as exc:
                        self._journal.mark(
                            order.client_order_id,
                            "rejected",
                            resolution_reason=str(exc),
                        )
                        definite_failures.append((index, order, exc))
                    except Exception as exc:  # noqa: BLE001 - broker outcome is ambiguous
                        if not ambiguous:
                            self._pause("order_outcome_ambiguous")
                        self._journal.mark(
                            order.client_order_id,
                            "ambiguous",
                            resolution_reason="staged sibling outcome is ambiguous",
                        )
                        ambiguous.append((index, order, exc))
                siblings_finished = time.perf_counter()
            mode = self._apply_controls()
            if mode is not ControlMode.RUN:
                self._reject_reserved_legs(
                    cycle_id, prepared, "control activated during staged batch submission"
                )
                raise ExecutionPaused("control activated during staged batch submission")
            if ambiguous:
                try:
                    self.reconcile()
                except Exception:
                    pass
                try:
                    self._apply_controls()
                except Exception:
                    LOGGER.exception("control check after ambiguous staged sibling failed")
                raise ExecutionPaused(
                    "order outcome requires reconciliation; do not retry"
                ) from ambiguous[0][2]
            if definite_failures:
                missing = ",".join(order.client_order_id for _, order, _ in definite_failures)
                self._alert(
                    f"three_leg_partial_submission cycle_id={cycle_id} "
                    f"filled={sum(receipt is not None for receipt in receipts)} "
                    f"missing={missing}"
                )
                filled = tuple(receipt for receipt in receipts if receipt is not None)
                if filled:
                    self.note_broker_activity()
                    self._has_submitted_entry = True
                    self._positions = tuple(
                        position
                        for position in self._positions
                        if position.deal_id not in {receipt.deal_id for receipt in filled}
                    ) + tuple(receipt.position for receipt in filled)
                    self._schedule_post_submit_verification()
                self.reconcile()
                return tuple(receipts)
            self.note_broker_activity()
            self._has_submitted_entry = True
            self._positions = tuple(
                position
                for position in self._positions
                if position.deal_id not in {r.deal_id for r in receipts if r is not None}
            ) + tuple(r.position for r in receipts if r is not None)
            self._schedule_post_submit_verification()
            LOGGER.info(
                "staged batch order submit timing cycle_id=%s client_order_id=null "
                "operation_class=entry legs=%s leg1_ms=%.1f siblings_ms=%.1f "
                "total_ms=%.1f alert_to_entry_ms=%s",
                cycle_id,
                len([receipt for receipt in receipts if receipt is not None]),
                (leg1_finished - started) * 1000,
                (siblings_finished - siblings_started) * 1000,
                (time.perf_counter() - batch_started) * 1000,
                self._since_alert(alert_received_at),
            )
            return tuple(receipts)
        finally:
            self._batch_submission = False

    def submit_batch(
        self, cycle_id: str, orders: Sequence[OrderRequest]
    ) -> Sequence[OrderReceipt | None]:
        """Submit a pre-approved three-leg group with shared broker checks.

        The caller has already evaluated Guardian once and bound each leg to
        ``<cycle_id>-tpN``.  Run one reconciliation before the group and one
        after it; individual ``submit`` calls keep their lease, control,
        journal, receipt and stop validation while avoiding nine repeated
        position/activity reads for a three-leg entry.
        """
        if len(orders) != 3:
            raise ExecutionPaused("batch submission requires exactly three orders")
        if not self._await_entry_reconcile(cycle_id):
            raise ExecutionPaused("broker state mismatch")
        with self._submission_lock():
            if self._batch_submission:
                raise ExecutionPaused("nested batch submission")
            if not self._started:
                raise ExecutionPaused("execution has not started")
            alert_received_at = self._alert_received_at.pop(cycle_id, None)
            mode = self._apply_controls()
            if mode is not ControlMode.RUN or self._paused:
                if self._unreachable_retry_at is not None:
                    raise BrokerUnreachable("broker unreachable; entry skipped")
                raise ExecutionPaused(self._latched_pause_reason())
            if self._staged_leg_submission:
                try:
                    # The overlapped reconcile is only a broker-state snapshot;
                    # P&L is evaluated on the valid snapshot immediately before
                    # reserving or sending leg 1.
                    self._check_pnl(self._positions)
                except Exception:
                    self._pause("entry_preflight_failed")
                    raise ExecutionPaused("entry preflight failed") from None
                return self._submit_staged_batch(
                    cycle_id,
                    orders,
                    alert_received_at=alert_received_at,
                    batch_started=time.perf_counter(),
                )
            batch_started = time.perf_counter()
            reconcile_started = batch_started
            if self._reconcile_needed():
                if not self.reconcile():
                    if self._unreachable_retry_at is not None:
                        raise BrokerUnreachable("broker unreachable; entry skipped")
                    raise ExecutionPaused("broker state mismatch")
            else:
                try:
                    self._check_pnl(self._positions)
                except Exception:
                    self._pause("entry_preflight_failed")
                    raise ExecutionPaused("entry preflight failed") from None
            reconcile_before_ms = (time.perf_counter() - reconcile_started) * 1000
            self._batch_submission = True
            started = time.perf_counter()
            receipts: list[OrderReceipt | None] = []
            prepared: list[tuple[str, OrderRequest]] = []
            preflight_ms = 0.0
            broker_call_ms = 0.0
            batch_place: Callable[..., Sequence[OrderReceipt]] | None = None
            broker_started = False
            try:
                candidate_batch_place = getattr(self._broker, "place_orders_batch", None)
                batch_enabled = getattr(self._broker, "batch_submission_enabled", True)
                if callable(candidate_batch_place) and batch_enabled:
                    batch_place = candidate_batch_place
                if callable(batch_place):
                    leg_by_client_id: dict[str, str] = {}
                    for index, order in enumerate(orders, start=1):
                        leg_cycle = bounded_leg_cycle_id(cycle_id, index)
                        leg_by_client_id[order.client_order_id] = leg_cycle
                        self._order_without_server_side_stop = order.stop_level is None
                        try:
                            self._execution_lease.check()
                            self._guardian_lease.check()
                            approval = self._approve(order, leg_cycle)
                            decision = approval.decision
                            if (
                                approval.order != order
                                or approval.cycle_id != leg_cycle
                                or not decision.approved
                                or not decision.audit_written
                                or decision.halt_system
                                or decision.approved_size != order.size
                            ):
                                raise ExecutionPaused("exact-order Guardian approval is required")
                            if self._journal.reserve(leg_cycle, order):
                                prepared.append((leg_cycle, order))
                            self._execution_lease.check()
                            self._guardian_lease.check()
                        except BrokerUnreachable:
                            raise
                        except Exception:
                            self._pause("entry_preflight_failed")
                            raise ExecutionPaused("entry preflight failed") from None
                    if len(prepared) == 0:
                        return (None, None, None)
                    preflight_ms = (time.perf_counter() - started) * 1000
                    mode = self._apply_controls()
                    if mode is not ControlMode.RUN:
                        raise ExecutionPaused("control activated before broker submission")
                    broker_started = True
                    broker_call_started = time.perf_counter()
                    set_retry_guard = getattr(self._broker, "set_batch_retry_guard", None)
                    if callable(set_retry_guard):
                        set_retry_guard(lambda: self._require_batch_retry_controls())
                    try:
                        with self._timing_context(cycle_id, "entry"):
                            batch_receipts = tuple(
                                batch_place(tuple(order for _, order in prepared))
                            )
                    finally:
                        if callable(set_retry_guard):
                            set_retry_guard(None)
                    broker_call_ms = (time.perf_counter() - broker_call_started) * 1000
                    if len(batch_receipts) != len(prepared):
                        raise ValueError("broker batch receipt count mismatch")
                    receipt_by_id = {receipt.client_order_id: receipt for receipt in batch_receipts}
                    for leg_cycle, order in prepared:
                        receipt = receipt_by_id.get(order.client_order_id)
                        if (
                            receipt is None
                            or receipt.client_order_id != order.client_order_id
                            or receipt.deal_id != receipt.position.deal_id
                            or receipt.position.epic != order.epic
                            or receipt.position.direction != order.direction
                            or receipt.position.size != order.size
                            or receipt.position.stop_level != order.stop_level
                        ):
                            raise ValueError("broker receipt mismatch")
                        self._journal.mark(leg_cycle, "submitted", deal_id=receipt.deal_id)
                    receipts.extend(receipt_by_id.get(order.client_order_id) for order in orders)
                else:
                    for index, order in enumerate(orders, start=1):
                        receipts.append(self.submit(bounded_leg_cycle_id(cycle_id, index), order))
                mode = self._apply_controls()
                if mode is ControlMode.KILL:
                    raise ExecutionPaused("kill activated during batch submission")
                self.note_broker_activity()
                self._has_submitted_entry = True
                new_positions = tuple(
                    receipt.position for receipt in receipts if receipt is not None
                )
                new_deal_ids = {position.deal_id for position in new_positions}
                self._positions = (
                    tuple(
                        position
                        for position in self._positions
                        if position.deal_id not in new_deal_ids
                    )
                    + new_positions
                )
                verification_started = time.perf_counter()
                self._schedule_post_submit_verification()
                verification_ms = (time.perf_counter() - verification_started) * 1000
                LOGGER.info(
                    "batch order submit timing cycle_id=%s client_order_id=null "
                    "operation_class=entry legs=%s reconcile_before_ms=%.1f "
                    "preflight_ms=%.1f broker_call_ms=%.1f verification_schedule_ms=%.1f "
                    "total_ms=%.1f alert_to_entry_ms=%s",
                    cycle_id,
                    len(receipts),
                    reconcile_before_ms,
                    preflight_ms,
                    broker_call_ms,
                    verification_ms,
                    (time.perf_counter() - batch_started) * 1000,
                    self._since_alert(alert_received_at),
                )
                return tuple(receipts)
            except BatchOrderError as exc:
                # A definite leg refusal is different from an ambiguous broker
                # outcome: keep accepted, stop-protected legs and report the
                # missing legs without latching the whole execution service.
                if not exc.ambiguous:
                    for receipt in exc.receipts:
                        self._journal.mark(
                            leg_by_client_id.get(receipt.client_order_id, receipt.client_order_id),
                            "submitted",
                            deal_id=receipt.deal_id,
                        )
                    missing_ids = tuple(order.client_order_id for order in exc.failed_orders)
                    for order in exc.rejected_orders:
                        self._journal.mark(
                            leg_by_client_id.get(order.client_order_id, order.client_order_id),
                            "rejected",
                            resolution_reason="three-leg leg refused after one bounded retry",
                        )
                    lease_error = next(
                        (
                            error
                            for error in exc.rejected_errors
                            if isinstance(error, LeaseLostBeforeRetry)
                        ),
                        None,
                    )
                    if lease_error is not None:
                        reason = f"{lease_error.lease}_lease_lost"
                        self._pause(reason)
                        raise ExecutionPaused(f"{reason} during batch submission") from None
                    try:
                        self._alert(
                            f"three_leg_partial_submission cycle_id={cycle_id} "
                            f"filled={len(exc.receipts)} missing={','.join(missing_ids)}"
                        )
                    except Exception:
                        pass
                    if not exc.receipts:
                        # Every leg was definitely refused. Surface the broker's
                        # sanitized code to Tai's one bounded stop-limit retry;
                        # do not latch the execution service for a known refusal.
                        raise ExecutionPaused(exc.refusal_reason or str(exc)) from None
                    mode = self._apply_controls()
                    if mode is ControlMode.KILL or self._journal.is_killed():
                        raise ExecutionPaused("kill activated during batch submission") from None
                    self.reconcile()
                    receipt_by_id = {receipt.client_order_id: receipt for receipt in exc.receipts}
                    return tuple(receipt_by_id.get(order.client_order_id) for order in orders)
                for receipt in exc.receipts:
                    try:
                        self._journal.mark(
                            leg_by_client_id.get(receipt.client_order_id, receipt.client_order_id),
                            "submitted",
                            deal_id=receipt.deal_id,
                        )
                    except Exception:
                        pass
                lease_error = next(
                    (
                        error
                        for error in exc.rejected_errors
                        if isinstance(error, LeaseLostBeforeRetry)
                    ),
                    None,
                )
                self._pause(
                    f"{lease_error.lease}_lease_lost"
                    if lease_error is not None
                    else "order_outcome_ambiguous"
                )
                for order in exc.rejected_orders:
                    try:
                        self._journal.mark(
                            leg_by_client_id.get(order.client_order_id, order.client_order_id),
                            "rejected",
                            resolution_reason="three-leg leg refused after one bounded retry",
                        )
                    except Exception:
                        pass
                for order in exc.ambiguous_orders:
                    try:
                        self._journal.mark(
                            leg_by_client_id.get(order.client_order_id, order.client_order_id),
                            "ambiguous",
                            resolution_reason="three-leg broker outcome is ambiguous",
                        )
                    except Exception:
                        pass
                if lease_error is None:
                    try:
                        self.reconcile()
                    except Exception:
                        pass
                try:
                    self._apply_controls()
                except Exception:
                    LOGGER.exception("control check after ambiguous batch failed")
                if lease_error is not None:
                    raise ExecutionPaused(
                        f"{lease_error.lease}_lease_lost during batch submission"
                    ) from None
                raise ExecutionPaused(
                    "order outcome requires reconciliation; do not retry"
                ) from None
            except Exception:
                if broker_started and callable(batch_place):
                    self._pause("order_outcome_ambiguous")
                    for leg_cycle, _order in prepared:
                        try:
                            self._journal.mark(leg_cycle, "ambiguous")
                        except Exception:
                            pass
                    try:
                        self.reconcile()
                    except Exception:
                        pass
                    try:
                        self._apply_controls()
                    except Exception:
                        LOGGER.exception("control check after ambiguous batch exception failed")
                    raise ExecutionPaused(
                        "order outcome requires reconciliation; do not retry"
                    ) from None
                for receipt in receipts:
                    position = getattr(receipt, "position", None)
                    deal_id = getattr(position, "deal_id", None)
                    if not deal_id:
                        continue
                    try:
                        self.note_broker_activity()
                        self._broker.close_position(deal_id)
                    except Exception:
                        LOGGER.exception("batch rollback close failed")
                    finally:
                        self.note_broker_activity()
                raise
            finally:
                self._batch_submission = False

    def soak_observation(self) -> Mapping[str, object]:
        """Expose the last order stop invariant check without secrets."""

        if self._order_without_server_side_stop is None:
            return {}
        return {"order_without_server_side_stop": self._order_without_server_side_stop}
