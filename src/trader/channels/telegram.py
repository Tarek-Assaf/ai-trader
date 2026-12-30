"""Safety-first Telegram long-poll channel.

The channel deliberately depends on a small transport protocol so all command,
allow-list, nonce and rate-limit behaviour can be tested without network calls.
The bot token is supplied only to :class:`TelegramBotTransport` and is never
included in logs or outbound application messages.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import secrets
import time
from collections import deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any, Protocol

from trader.core.accounts import current_account_id
from trader.execution.control import ControlMode, ControlWriter

LOGGER = logging.getLogger(__name__)
RESUME_CODE_SECONDS = 120
RESUME_CODE_ATTEMPTS = 3
_TRADE_CYCLE_LINE = re.compile(r"^Cycle: (tai-[a-z]+-\d{8}T\d{6}-[A-Z0-9_]{1,20})$", re.MULTILINE)
_DEALS_LINE = re.compile(r"^Deals?:\s*(.+)$", re.MULTILINE)
_ACCOUNT_LINE = re.compile(r"^Account:\s*(.+)$", re.MULTILINE)
_RESULT_LINE = re.compile(r"^RESULT\b", re.MULTILINE)
_DEAL_ID = re.compile(r"^[A-Za-z0-9:_-]{3,160}$")


def _closed_market_feed_warning(text: str) -> bool:
    """Suppress feed warnings only with recent evidence all markets are closed.

    Apply at delivery so recorder, Tai and queued warnings share the policy.
    Missing, old or unknown status never mutes an operational warning.
    """
    prefixes = (
        "Capital.com feed stalled since ",
        "Tai feed stale: no new closed minute",
        "Recorder degraded while the market is expected open.",
    )
    if not text.startswith(prefixes):
        return False
    import json
    import os
    from pathlib import Path

    path = Path(os.getenv("WORKSPACE_ROOT", "/workspace")) / "data/recorder-status.json"
    try:
        status = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(status, dict) or status.get("expected_open") is not False:
            return False
        stamp = datetime.fromisoformat(status["last_liveness_at"])
        if stamp.tzinfo is None:
            return False
        age = (datetime.now(UTC) - stamp).total_seconds()
        return 0 <= age <= 180
    except (OSError, ValueError, TypeError, KeyError):
        return False


class TelegramTransport(Protocol):
    """Minimal transport used by the channel and its tests."""

    def get_updates(self, offset: int | None, timeout: int) -> Sequence[Mapping[str, Any]]: ...

    def send_message(
        self, chat_id: str, text: str, *, reply_markup: Mapping[str, Any] | None = None
    ) -> None: ...

    def send_photo(self, chat_id: str, photo: bytes, *, caption: str = "") -> None: ...

    def answer_callback(self, callback_id: str, text: str = "") -> None: ...


class AuditSink(Protocol):
    def append(self, event: Any) -> None: ...


class Flattener(Protocol):
    def __call__(self) -> bool: ...


class ChartRenderer(Protocol):
    """Build a headless PNG for an owner chart request."""

    def __call__(self, command: str, argument: str) -> bytes: ...


class MessageRouter(Protocol):
    """Async natural-language router used for non-command owner messages."""

    async def route(self, text: str) -> Any: ...


class ProposalDecisionHandler(Protocol):
    """Record an owner decision about a research proposal only."""

    def __call__(self, proposal_id: str, decision: str, chat_id: str) -> str: ...


@dataclass(frozen=True, slots=True)
class Alert:
    """An outbound alert with a stable key for de-duplication."""

    alert_key: str
    text: str
    # Optional side-channel metadata for durable delivery correlation.  It is
    # never rendered or sent to Telegram; result alerts use it for sibling deal
    # ids and the originating cycle without changing owner-facing text.
    metadata: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class PendingNonce:
    nonce: str
    action: str
    expires_at: float


class NonceStore:
    """Single-use callback nonces, optionally persisted for long-lived workflows.

    Control confirmations stay in memory by default.  Research proposal buttons can
    use a separate persisted instance so a Telegram restart does not invalidate an
    owner decision that is still waiting for a response.
    """

    def __init__(
        self,
        *,
        ttl_seconds: float = 60.0,
        clock: Callable[[], float] = time.time,
        state_path: str | Path | None = None,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValueError("nonce TTL must be positive")
        self._ttl = ttl_seconds
        self._clock = clock
        self._state_path = Path(state_path) if state_path is not None else None
        self._values: dict[str, PendingNonce] = {}
        self._lock = Lock()
        self._load()

    def _load(self) -> None:
        if self._state_path is None or not self._state_path.exists():
            return
        now = self._clock()
        try:
            raw = json.loads(self._state_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            self._values = {
                str(nonce): PendingNonce(str(nonce), str(item["action"]), float(item["expires_at"]))
                for nonce, item in raw.items()
                if isinstance(item, Mapping)
                and isinstance(item.get("action"), str)
                and float(item.get("expires_at", 0)) >= now
            }
        except (OSError, ValueError, TypeError, KeyError):
            # A corrupt optional proposal nonce file must fail closed, not stop the bot.
            self._values = {}

    def _persist_locked(self) -> None:
        if self._state_path is None:
            return
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                nonce: {"action": item.action, "expires_at": item.expires_at}
                for nonce, item in self._values.items()
            }
            temporary = self._state_path.with_name(self._state_path.name + ".tmp")
            temporary.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
            temporary.replace(self._state_path)
        except OSError:
            LOGGER.warning("persistent nonce state unavailable", exc_info=True)

    def issue(self, action: str) -> str:
        if not action.strip():
            raise ValueError("nonce action must not be empty")
        nonce = secrets.token_urlsafe(18)
        now = self._clock()
        with self._lock:
            self._values = {
                key: value for key, value in self._values.items() if value.expires_at >= now
            }
            self._values[nonce] = PendingNonce(nonce, action, now + self._ttl)
            self._persist_locked()
        return nonce

    def consume(self, nonce: str, action: str) -> bool:
        now = self._clock()
        with self._lock:
            item = self._values.pop(nonce, None)
            self._persist_locked()
        return item is not None and item.action == action and item.expires_at >= now

    def consume_any(self, nonce: str) -> bool:
        """Consume a nonce without requiring an action, for cancellation."""
        now = self._clock()
        with self._lock:
            item = self._values.pop(nonce, None)
            self._persist_locked()
        return item is not None and item.expires_at >= now

    def consume_prefix(self, nonce: str, prefix: str) -> str | None:
        """Consume a nonce and return its action when it starts with ``prefix``."""
        now = self._clock()
        with self._lock:
            item = self._values.pop(nonce, None)
            self._persist_locked()
        if item is None or item.expires_at < now or not item.action.startswith(prefix):
            return None
        return item.action


class AlertLimiter:
    """Per-key alert limiter; a flapping condition cannot spam the owner."""

    def __init__(
        self, *, interval_seconds: float = 300.0, clock: Callable[[], float] = time.time
    ) -> None:
        if interval_seconds < 0:
            raise ValueError("alert interval cannot be negative")
        self._interval = interval_seconds
        self._clock = clock
        self._sent: dict[str, float] = {}
        self._lock = Lock()

    def allow(self, alert_key: str) -> bool:
        now = self._clock()
        with self._lock:
            previous = self._sent.get(alert_key)
            if previous is not None and now - previous < self._interval:
                return False
            self._sent[alert_key] = now
            return True


class AccountPanel(Protocol):
    """Per-account controls the channel can steer: one account, or every account."""

    def numbers(self) -> tuple[str, ...]: ...

    def has(self, number: str) -> bool: ...

    def writer(self, number: str | None) -> ControlWriter: ...

    def mode(self, number: str | None) -> ControlMode: ...

    def global_mode(self) -> ControlMode: ...


class TelegramChannel:
    """Long-poll Telegram channel with deterministic control commands.

    ``render`` callbacks provide application data while this class owns all
    safety-sensitive routing. Non-owner updates are logged by chat-id hash only
    and receive no reply. Outbound delivery failures are queued and retried by
    :meth:`flush`; callers can run it from a worker without blocking execution.
    """

    COMMANDS = {
        "/status",
        "/positions",
        "/trades",
        "/pnl",
        "/pause",
        "/resume",
        "/risk_override",
        "/risk_override_off",
        "/stop",
        "/kill",
        "/risk",
        "/report",
        "/soak",
        "/lab",
        "/chart",
        "/discover",
        "/help",
    }

    def __init__(
        self,
        transport: TelegramTransport,
        owner_chat_ids: Iterable[str],
        *,
        control_writer: ControlWriter | None = None,
        current_mode: Callable[[], ControlMode] | None = None,
        flatten: Flattener | None = None,
        render: Callable[[str, str], str] | None = None,
        render_chart: Callable[[str, str], bytes] | None = None,
        router: MessageRouter | None = None,
        authorize_resume: Callable[[], bool] | None = None,
        resume_totp_secret: str | None = None,
        risk_override_handler: Callable[[str | None, bool], str] | None = None,
        proposal_decision_handler: ProposalDecisionHandler | None = None,
        audit: AuditSink | None = None,
        nonce_store: NonceStore | None = None,
        proposal_nonce_store: NonceStore | None = None,
        alert_limiter: AlertLimiter | None = None,
        max_queue: int = 128,
        accounts: AccountPanel | None = None,
        account_ready: Callable[[str | None], bool] | None = None,
        enabled: bool = True,
    ) -> None:
        ids = frozenset(value.strip() for value in owner_chat_ids if value.strip())
        if not ids:
            raise ValueError("at least one owner Telegram chat id is required")
        if max_queue <= 0:
            raise ValueError("outbound queue size must be positive")
        if control_writer is None:
            raise ValueError("a control writer is required")
        self._transport = transport
        self._owner_ids = ids
        self._control_writer = control_writer
        self._accounts = accounts
        # The main process uses this bounded probe before changing a numbered
        # account's control key.  A worker that is still booting must not turn
        # a queued /resume into a misleading successful request.
        self._account_ready = account_ready
        self._current_mode = current_mode
        self._flatten = flatten
        self._render = render or (lambda command, argument: f"{command}: {argument}".strip())
        self._render_chart = render_chart
        self._router = router
        self._authorize_resume = authorize_resume
        self._totp_secret = (resume_totp_secret or "").strip()
        self._risk_override_handler = risk_override_handler
        self._proposal_decision_handler = proposal_decision_handler
        self._enabled = bool(enabled)
        # chat id -> (expires at, failed attempts); the code itself is never stored or logged.
        self._awaiting_code: dict[str, tuple[float, int, str | None]] = {}
        self._awaiting_override_code: dict[str, tuple[float, int, str | None, bool]] = {}
        self._last_totp_step: int | None = None
        self._audit = audit
        self._nonces = nonce_store or NonceStore()
        self._proposal_nonces = proposal_nonce_store or NonceStore(ttl_seconds=7 * 24 * 60 * 60)
        self._alerts = alert_limiter or AlertLimiter()
        self._queue: deque[tuple[str, str, Mapping[str, Any] | None, Mapping[str, Any] | None]] = (
            deque(maxlen=max_queue)
        )
        self._result_attempts: dict[tuple[str, str], int] = {}
        self._seen_result_ids: set[str] = set()
        self._offset: int | None = None
        self._lock = Lock()
        # Worker accounts do not run the Telegram polling loop. Serialize their
        # background flushes so concurrent alerts cannot reorder or double-send.
        self._flush_lock = Lock()

    @classmethod
    def from_owner_ids(
        cls, transport: TelegramTransport, owner_chat_ids: str, **kwargs: Any
    ) -> TelegramChannel:
        """Build from the comma-separated environment setting."""
        return cls(transport, owner_chat_ids.split(","), **kwargs)

    def poll_once(self, *, timeout: int = 30) -> int:
        """Process one bounded long-poll batch and return its update count."""
        updates = self._transport.get_updates(self._offset, timeout)
        for update in updates:
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                self._offset = update_id + 1
            self.handle_update(update)
        self.flush()
        return len(updates)

    def run(self, *, stop: Callable[[], bool] | None = None, timeout: int = 30) -> None:
        """Run long-polling until ``stop`` returns true."""
        should_stop = stop or (lambda: False)
        consecutive_failures = 0
        while not should_stop():
            try:
                self.poll_once(timeout=timeout)
                consecutive_failures = 0
            except Exception as exc:  # noqa: BLE001 - keep the channel alive
                consecutive_failures = min(consecutive_failures + 1, 5)
                delay = min(30.0, float(2 ** (consecutive_failures - 1)))
                LOGGER.warning(
                    "telegram poll failed (%s); backing off %.1fs",
                    type(exc).__name__,
                    delay,
                )
                if not should_stop():
                    time.sleep(delay)

    def handle_update(self, update: Mapping[str, Any]) -> None:
        message = update.get("message")
        if isinstance(message, Mapping):
            chat = message.get("chat")
            text = message.get("text")
            if isinstance(chat, Mapping) and isinstance(text, str):
                chat_id = self._chat_id(chat.get("id"))
                if chat_id is not None:
                    self.handle_message(chat_id, text)
        callback = update.get("callback_query")
        if isinstance(callback, Mapping):
            self._handle_callback(callback)

    def handle_message(self, chat_id: str, text: str) -> None:
        if chat_id not in self._owner_ids:
            LOGGER.info(
                "ignored non-owner telegram update",
                extra={"chat_hash": self._hash(chat_id)},
            )
            return
        if chat_id in self._awaiting_override_code and self._handle_override_code(chat_id, text):
            return
        if chat_id in self._awaiting_code and self._handle_resume_code(chat_id, text):
            return
        command, argument = self._parse_command(text)
        if command in {"/resume", "/pause", "/stop", "/kill"}:
            known, account = self._resolve_account(chat_id, command, argument)
            if not known:
                return
            if command == "/resume":
                if not self._resume_mode_is_safe(chat_id, account=account):
                    return
                nonce = self._nonces.issue(self._resume_purpose(account))
                target = f" for account {account}" if account else ""
                self._send(
                    chat_id,
                    f"Confirm resume{target}?",
                    reply_markup=self._buttons(nonce, "resume", account),
                )
                return
            self._apply_safe_control(chat_id, command, account)
            return
        if command in {"/risk_override", "/risk_override_off"}:
            known, account = self._resolve_account(chat_id, command, argument)
            if not known:
                return
            self._start_risk_override(chat_id, account, enabled=command == "/risk_override")
            return
        if command == "/help":
            lines = ["Supported commands: " + ", ".join(sorted(self.COMMANDS))]
            if self._accounts is not None and len(self._accounts.numbers()) > 1:
                lines.append(
                    "Add an account number to steer one account, for example /pause 02 or "
                    "/resume 02. Without a number the command applies to every account. "
                    f"Accounts: {', '.join(self._accounts.numbers())}."
                )
            self._send(chat_id, "\n".join(lines))
            return
        if command == "/trades":
            choice = argument.lower().strip()
            choice_word = choice.split(maxsplit=1)[0] if choice else ""
            if choice in {"open", "positions"}:
                self._send(chat_id, self._render("/positions", ""))
            elif choice_word in {"history", "recent", "report"} or choice.isdecimal():
                self._send(chat_id, self._render("/trades", argument))
            else:
                self._send(
                    chat_id,
                    "Which would you like to see?",
                    reply_markup={
                        "inline_keyboard": [
                            [
                                {"text": "Open positions", "callback_data": "trades_open"},
                                {"text": "Recent trade history", "callback_data": "trades_history"},
                            ]
                        ]
                    },
                )
            return
        if command == "/report":
            period = argument.lower().strip()
            if period in {"daily", "weekly", "monthly"}:
                self._send(chat_id, self._render("/report", period))
            else:
                self._send(
                    chat_id,
                    "Which report would you like to see?",
                    reply_markup={
                        "inline_keyboard": [
                            [
                                {"text": "Daily report", "callback_data": "report_daily"},
                                {"text": "Weekly report", "callback_data": "report_weekly"},
                                {"text": "Monthly report", "callback_data": "report_monthly"},
                            ]
                        ]
                    },
                )
            return
        if (
            command == "/chart" or (command == "/lab" and argument.lower().startswith("chart"))
        ) and self._render_chart is not None:
            self._send_chart(chat_id, argument)
            return
        if command is None and self._router is not None:
            try:
                result = asyncio.run(self._router.route(text))
                chart_argument = getattr(result, "chart_argument", None)
                if isinstance(chart_argument, str) and self._render_chart is not None:
                    self._send_chart(chat_id, chart_argument)
                    return
                reply = getattr(result, "reply", "The assistant is limited right now.")
            except Exception:
                LOGGER.warning(
                    "telegram chat routing failed", extra={"chat_hash": self._hash(chat_id)}
                )
                reply = "The assistant is limited right now; /status and /stop still work."
            self._send(chat_id, str(reply))
            return
        if command is None:
            return
        self._send(chat_id, self._render(command, argument))

    def _send_chart(self, chat_id: str, argument: str) -> None:
        try:
            renderer = self._render_chart
            if renderer is None:
                self._send(chat_id, self._render("/chart", argument))
                return
            image = renderer("/chart", argument)
            if not isinstance(image, bytes) or not image:
                raise ValueError("chart renderer returned no PNG")
            self._transport.send_photo(chat_id, image, caption=f"Chart: {argument}".strip())
        except Exception:
            LOGGER.warning(
                "telegram chart delivery failed", extra={"chat_hash": self._hash(chat_id)}
            )
            self._send(chat_id, "Chart is unavailable right now.")

    def send_alert(self, alert: Alert, *, chat_id: str | None = None) -> bool:
        """Queue a rate-limited alert; returns false when suppressed."""
        result = self._result_details(alert.text, alert.metadata)
        owners = [chat_id] if chat_id is not None else list(self._owner_ids)
        if not self._enabled:
            if result is not None:
                for owner in owners:
                    self._record_result_delivery(
                        owner,
                        result,
                        status="disabled",
                        attempted_at=datetime.now(UTC),
                        completed_at=datetime.now(UTC),
                        elapsed_ms=0.0,
                    )
            return False
        if not self._alerts.allow(alert.alert_key):
            if result is not None:
                for owner in owners:
                    self._record_result_delivery(
                        owner,
                        result,
                        status="skipped_duplicate",
                        attempted_at=datetime.now(UTC),
                        completed_at=datetime.now(UTC),
                        elapsed_ms=0.0,
                    )
            return False
        if result is not None:
            with self._lock:
                duplicate = result["result_id"] in self._seen_result_ids
                if not duplicate:
                    self._seen_result_ids.add(result["result_id"])
            if duplicate:
                for owner in owners:
                    self._record_result_delivery(
                        owner,
                        result,
                        status="skipped_duplicate",
                        attempted_at=datetime.now(UTC),
                        completed_at=datetime.now(UTC),
                        elapsed_ms=0.0,
                    )
                return False
        for owner in owners:
            self._enqueue(owner, alert.text, None, result)
        return True

    def flush(self) -> None:
        """Retry queued outbound messages once; failures remain queued."""
        with self._flush_lock:
            with self._lock:
                pending = list(self._queue)
                self._queue.clear()
            for chat_id, text, markup, result in pending:
                attempted_at = datetime.now(UTC)
                started = time.monotonic()
                try:
                    self._transport.send_message(chat_id, text, reply_markup=markup)
                except Exception as exc:
                    with self._lock:
                        self._queue.append((chat_id, text, markup, result))
                    LOGGER.warning(
                        "telegram delivery failed", extra={"chat_hash": self._hash(chat_id)}
                    )
                    self._log_trade_delivery(chat_id, text, "failed")
                    if result is not None:
                        self._record_result_delivery(
                            chat_id,
                            result,
                            status="failed",
                            attempted_at=attempted_at,
                            completed_at=datetime.now(UTC),
                            elapsed_ms=(time.monotonic() - started) * 1000,
                            error=exc,
                        )
                else:
                    self._log_trade_delivery(chat_id, text, "delivered")
                    if result is not None:
                        self._record_result_delivery(
                            chat_id,
                            result,
                            status="delivered",
                            attempted_at=attempted_at,
                            completed_at=datetime.now(UTC),
                            elapsed_ms=(time.monotonic() - started) * 1000,
                        )

    def flush_with_retry(
        self,
        *,
        attempts: int = 3,
        backoff_seconds: Sequence[float] = (0.25, 0.5),
        sleep: Callable[[float], None] = time.sleep,
    ) -> bool:
        """Drain worker alerts with a small off-order-path retry budget.

        Account workers have polling disabled, so a transient Telegram
        ``ConnectError`` otherwise leaves a message queued until the next alert.
        Each attempt drains at most the current queue, and ``flush`` serializes
        concurrent workers. The method never touches execution or broker state.
        """
        if attempts <= 0:
            raise ValueError("attempts must be positive")
        for attempt in range(attempts):
            self.flush()
            with self._lock:
                pending = bool(self._queue)
            if not pending:
                return True
            if attempt + 1 < attempts:
                delay = (
                    backoff_seconds[min(attempt, len(backoff_seconds) - 1)]
                    if backoff_seconds
                    else 0.0
                )
                if delay > 0:
                    sleep(delay)
        return False

    def _log_trade_delivery(self, chat_id: str, text: str, status: str) -> None:
        """Record which account's trade entry message reached a chat; never the text."""
        match = _TRADE_CYCLE_LINE.search(text)
        if match is None:
            return
        try:
            account = current_account_id()
        except ValueError:
            account = "unknown"
        # Fields go in the message itself: the log formatter does not print extras.
        LOGGER.info(
            "telegram trade alert delivery delivery_ts=%s account=%s cycle_id=%s "
            "chat_hash=%s delivery_status=%s",
            datetime.now(UTC).isoformat(),
            account,
            match.group(1),
            self._hash(chat_id),
            status,
        )

    def _result_details(
        self, text: str, metadata: Mapping[str, Any] | None
    ) -> dict[str, Any] | None:
        """Build redacted correlation data for a result alert only."""
        if _RESULT_LINE.search(text) is None:
            return None
        cycle_match = _TRADE_CYCLE_LINE.search(text)
        cycle_id = cycle_match.group(1) if cycle_match else None
        deal_ids: list[str] = []
        if isinstance(metadata, Mapping):
            raw_deals = metadata.get("deal_ids")
            if isinstance(raw_deals, Sequence) and not isinstance(raw_deals, str):
                deal_ids.extend(str(item).strip() for item in raw_deals)
            raw_cycle = metadata.get("cycle_id")
            if cycle_id is None and isinstance(raw_cycle, str) and raw_cycle.strip():
                cycle_id = raw_cycle.strip()[:160]
        if not deal_ids:
            deals_match = _DEALS_LINE.search(text)
            if deals_match:
                deal_ids = [part.strip() for part in deals_match.group(1).split(",")]
            else:
                deal_match = re.search(r"^Deal:\s*(.+)$", text, re.MULTILINE)
                if deal_match:
                    deal_ids = [deal_match.group(1).strip()]
        deal_ids = sorted({item for item in deal_ids if _DEAL_ID.fullmatch(item)})
        if cycle_id is None and deal_ids:
            cycle_id = self._cycle_for_deals(deal_ids)
        if cycle_id is None:
            cycle_id = "unknown"
        account_match = _ACCOUNT_LINE.search(text)
        account = account_match.group(1).strip() if account_match else None
        if not account:
            try:
                account = current_account_id()
            except ValueError:
                account = "unknown"
        content_hash = self._hash(text)
        identity = "|".join((cycle_id, account, *deal_ids, content_hash))
        result_id = "result-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]
        details: dict[str, Any] = {
            "cycle_id": cycle_id,
            "account_label": account[:160],
            "deal_ids": deal_ids,
            "result_id": result_id,
            "content_hash": content_hash,
            "occurred_at_utc": datetime.now(UTC).isoformat(),
        }
        if isinstance(metadata, Mapping):
            close_reason = metadata.get("close_reason")
            if isinstance(close_reason, str) and close_reason.strip():
                details["close_reason"] = close_reason.strip()[:160]
            leg_reasons = metadata.get("leg_reasons")
            if isinstance(leg_reasons, Sequence) and not isinstance(leg_reasons, str):
                details["leg_reasons"] = [str(item).strip()[:160] for item in leg_reasons]
            closed_at = metadata.get("closed_at_utc")
            if isinstance(closed_at, str) and closed_at.strip():
                details["closed_at_utc"] = closed_at.strip()[:64]
        return details

    def _cycle_for_deals(self, deal_ids: Sequence[str]) -> str | None:
        finder = getattr(self._audit, "cycle_id_for_deals", None)
        if not callable(finder):
            return None
        try:
            found = finder(tuple(deal_ids))
        except Exception:  # noqa: BLE001 - audit lookup must not affect delivery
            LOGGER.warning("telegram result cycle lookup failed", exc_info=True)
            return None
        return found if isinstance(found, str) and found else None

    def _record_result_delivery(
        self,
        chat_id: str,
        result: Mapping[str, Any],
        *,
        status: str,
        attempted_at: datetime,
        completed_at: datetime,
        elapsed_ms: float,
        error: BaseException | None = None,
    ) -> None:
        if self._audit is None:
            return
        key = (str(result["result_id"]), self._hash(chat_id))
        with self._lock:
            attempt_no = self._result_attempts.get(key, 0) + 1
            self._result_attempts[key] = attempt_no
        payload: dict[str, Any] = {
            "event": "telegram_trade_alert_delivery",
            "cycle_id": result["cycle_id"],
            "account_label": result["account_label"],
            "deal_ids": list(result["deal_ids"]),
            "result_id": result["result_id"],
            "occurred_at_utc": result["occurred_at_utc"],
            "attempted_at_utc": attempted_at.isoformat(),
            "completed_at_utc": completed_at.isoformat(),
            "channel": "telegram",
            "status": status,
            "latency_ms": max(0.0, float(elapsed_ms)),
            "content_hash": result["content_hash"],
            "attempt_no": attempt_no,
        }
        for field in ("close_reason", "leg_reasons", "closed_at_utc"):
            if field in result:
                payload[field] = result[field]
        if error is not None:
            payload["error_class"] = type(error).__name__
            status_code = getattr(error, "status_code", None)
            response = getattr(error, "response", None)
            if status_code is None and response is not None:
                status_code = getattr(response, "status_code", None)
            if isinstance(status_code, int) and 100 <= status_code <= 599:
                payload["http_status"] = status_code
        try:
            from trader.core.audit import AuditEvent

            self._audit.append(
                AuditEvent(
                    event_type="telegram_trade_alert_delivery",
                    payload=payload,
                    cycle_id=str(result["cycle_id"]),
                )
            )
        except Exception:  # noqa: BLE001 - audit must never block Telegram/trading
            LOGGER.warning("telegram result delivery audit write failed", exc_info=True)

    def _resolve_account(
        self, chat_id: str, command: str, argument: str
    ) -> tuple[bool, str | None]:
        """Which account a control command names: (understood, number); None means all.

        A number that is not a known account is refused: it never falls back to every account.
        """
        name = argument.strip().lower()
        if not name:
            return True, None
        number = name.removeprefix("acct-").removeprefix("account").strip()
        if number.isdigit():
            number = number.zfill(2)
        if self._accounts is not None and self._accounts.has(number):
            return True, number
        known = ", ".join(self._accounts.numbers()) if self._accounts is not None else "none"
        self._send(
            chat_id,
            f"{command} was not applied: no account '{argument.strip()[:20]}'. "
            f"Accounts: {known}. Send {command} alone to apply it to every account.",
        )
        return False, None

    @staticmethod
    def _resume_purpose(account: str | None) -> str:
        return f"resume:{account}" if account else "resume"

    def _writer_for(self, account: str | None) -> ControlWriter:
        if self._accounts is not None:
            return self._accounts.writer(account)
        return self._control_writer

    def _apply_safe_control(self, chat_id: str, command: str, account: str | None = None) -> None:
        mode = {
            "/pause": ControlMode.PAUSE,
            "/stop": ControlMode.PAUSE,
            "/kill": ControlMode.KILL,
        }[command]
        previous = "unknown"
        scope = f" for account {account}" if account else ""
        try:
            self._writer_for(account).set(mode)
        except Exception:
            self._audit_event(f"{command}_rejected", chat_id, previous, "unknown", None)
            self._send(chat_id, "Execution control is unavailable; execution remains halted.")
            return
        if command in {"/stop", "/kill"} and account is None and self._flatten is not None:
            try:
                flattened = self._flatten()
            except Exception:
                flattened = False
            if not flattened:
                self._send(chat_id, "Flattening is incomplete; execution remains halted.")
                self._audit_event(command, chat_id, previous, mode.value, None)
                return
        self._audit_event(command, chat_id, previous, mode.value, None)
        self._send(chat_id, f"{command} accepted{scope}; execution mode is {mode.value}.")

    def _handle_callback(self, callback: Mapping[str, Any]) -> None:
        callback_id = callback.get("id")
        data = callback.get("data")
        message = callback.get("message")
        chat = message.get("chat") if isinstance(message, Mapping) else None
        chat_id = self._chat_id(chat.get("id")) if isinstance(chat, Mapping) else None
        if not isinstance(callback_id, str) or not isinstance(data, str) or chat_id is None:
            return
        if chat_id not in self._owner_ids:
            LOGGER.info(
                "ignored non-owner telegram callback",
                extra={"chat_hash": self._hash(chat_id)},
            )
            return
        action, _, rest = data.partition(":")
        nonce, _, callback_account = rest.partition(":")
        account = callback_account or None
        if action in {"proposal_accept", "proposal_refuse", "proposal_ask_more"}:
            proposal_action = self._proposal_nonces.consume_prefix(nonce, "proposal:")
            proposal_id = proposal_action.removeprefix("proposal:") if proposal_action else None
            if not proposal_id:
                self._transport.answer_callback(callback_id, "Expired or invalid proposal")
                self._audit_event(
                    "proposal_decision_rejected", chat_id, "unknown", "unknown", nonce
                )
                return
            decision = {
                "proposal_accept": "accept",
                "proposal_refuse": "refuse",
                "proposal_ask_more": "ask_more",
            }[action]
            try:
                if self._proposal_decision_handler is None:
                    raise RuntimeError("proposal decision handler unavailable")
                result = self._proposal_decision_handler(proposal_id, decision, chat_id)
                callback_status = "recorded"
            except Exception:
                result = "Proposal decision could not be recorded; nothing was changed."
                callback_status = "failed"
            self._transport.answer_callback(
                callback_id,
                "Decision recorded" if callback_status == "recorded" else "Decision failed",
            )
            self._audit_event(f"proposal_{decision}", chat_id, "research", callback_status, nonce)
            self._send(chat_id, str(result))
            return
        if action in {"trades_open", "trades_history"}:
            self._transport.answer_callback(callback_id, "")
            if action == "trades_open":
                self._send(chat_id, self._render("/positions", ""))
            else:
                self._send(chat_id, self._render("/trades", "history"))
            return
        if action in {"report_daily", "report_weekly", "report_monthly"}:
            self._transport.answer_callback(callback_id, "")
            period = action.removeprefix("report_")
            self._send(chat_id, self._render("/report", period))
            return
        if action in {"confirm_risk_override", "confirm_risk_override_off"}:
            if not self._nonces.consume(
                nonce, f"risk_override:{account}:{action == 'confirm_risk_override'}"
            ):
                self._transport.answer_callback(callback_id, "Expired or invalid confirmation")
                self._audit_event("risk_override_rejected", chat_id, "unknown", "unknown", nonce)
                return
            enabled = action == "confirm_risk_override"
            if self._totp_secret:
                self._awaiting_override_code[chat_id] = (
                    time.monotonic() + RESUME_CODE_SECONDS,
                    0,
                    account,
                    enabled,
                )
                self._transport.answer_callback(callback_id, "Send your 6-digit code")
                self._send(
                    chat_id,
                    "Reply with the 6-digit code to change the bounded P&L override "
                    f"(valid {RESUME_CODE_SECONDS} seconds).",
                )
                return
            self._complete_risk_override(chat_id, callback_id, account, enabled)
            return
        if action == "cancel":
            self._nonces.consume_any(nonce)
            self._transport.answer_callback(callback_id, "Cancelled")
            return
        if action != "confirm_resume" or not self._nonces.consume(
            nonce, self._resume_purpose(account)
        ):
            self._transport.answer_callback(callback_id, "Expired or invalid confirmation")
            self._audit_event("resume_rejected", chat_id, "unknown", "unknown", nonce)
            return
        if not self._resume_mode_is_safe(chat_id, callback_id=callback_id, account=account):
            return
        if self._totp_secret:
            self._awaiting_code[chat_id] = (time.monotonic() + RESUME_CODE_SECONDS, 0, account)
            self._transport.answer_callback(callback_id, "Send your 6-digit code")
            self._send(
                chat_id,
                "Reply with the 6-digit code from your authenticator app to resume "
                f"(valid {RESUME_CODE_SECONDS} seconds).",
            )
            return
        if self._authorize_resume is None or not self._authorize_resume():
            self._transport.answer_callback(callback_id, "Owner authorization failed")
            self._audit_event("resume_rejected", chat_id, "pause", "unknown", nonce)
            return
        self._complete_resume(chat_id, callback_id, nonce, account)

    def _handle_resume_code(self, chat_id: str, text: str) -> bool:
        """Consume a pending resume code; returns true when the message was the code reply."""
        expires, failures, account = self._awaiting_code[chat_id]
        code = text.strip()
        if time.monotonic() > expires:
            del self._awaiting_code[chat_id]
            self._send(chat_id, "The resume code window closed. Send /resume to start again.")
            return not (len(code) == 6 and code.isdigit())
        if not (len(code) == 6 and code.isdigit()):
            return False
        if not self._resume_mode_is_safe(chat_id, account=account):
            del self._awaiting_code[chat_id]
            return True
        from trader.control.totp import matching_totp_step

        step = matching_totp_step(self._totp_secret, code)
        if step is None or step == self._last_totp_step:
            failures += 1
            self._audit_event("resume_rejected", chat_id, "pause", "unknown", None)
            if failures >= RESUME_CODE_ATTEMPTS:
                del self._awaiting_code[chat_id]
                self._send(chat_id, "Wrong code three times. Send /resume to start again.")
            else:
                self._awaiting_code[chat_id] = (expires, failures, account)
                self._send(chat_id, "That code did not work. Check your authenticator and retry.")
            return True
        self._last_totp_step = step
        del self._awaiting_code[chat_id]
        self._complete_resume(chat_id, None, None, account)
        return True

    def _start_risk_override(self, chat_id: str, account: str | None, *, enabled: bool) -> None:
        if self._risk_override_handler is None:
            self._send(chat_id, "The bounded risk override is unavailable; risk remains enforced.")
            return
        purpose = f"risk_override:{account}:{enabled}"
        nonce = self._nonces.issue(purpose)
        target = f" for account {account}" if account else " for all accounts"
        action = "enable" if enabled else "disable"
        self._send(
            chat_id,
            f"Confirm {action} bounded P&L override{target}? It expires automatically.",
            reply_markup=self._buttons(
                nonce, "risk_override" if enabled else "risk_override_off", account
            ),
        )

    def _handle_override_code(self, chat_id: str, text: str) -> bool:
        expires, failures, account, enabled = self._awaiting_override_code[chat_id]
        code = text.strip()
        if time.monotonic() > expires:
            del self._awaiting_override_code[chat_id]
            self._send(chat_id, "The risk override code window closed. Send the command again.")
            return not (len(code) == 6 and code.isdigit())
        if not (len(code) == 6 and code.isdigit()):
            return False
        from trader.control.totp import matching_totp_step

        step = matching_totp_step(self._totp_secret, code)
        if step is None or step == self._last_totp_step:
            failures += 1
            self._audit_event("risk_override_rejected", chat_id, "unknown", "unknown", None)
            if failures >= RESUME_CODE_ATTEMPTS:
                del self._awaiting_override_code[chat_id]
                self._send(chat_id, "Wrong code three times. Send the risk override command again.")
            else:
                self._awaiting_override_code[chat_id] = (expires, failures, account, enabled)
                self._send(chat_id, "That code did not work. Check your authenticator and retry.")
            return True
        self._last_totp_step = step
        del self._awaiting_override_code[chat_id]
        self._complete_risk_override(chat_id, None, account, enabled)
        return True

    def _complete_risk_override(
        self, chat_id: str, callback_id: str | None, account: str | None, enabled: bool
    ) -> None:
        try:
            result = (
                self._risk_override_handler(account, enabled)
                if self._risk_override_handler
                else "Risk override unavailable."
            )
        except Exception:
            result = "Risk override unavailable; risk remains enforced."
        self._audit_event(
            "risk_override" if enabled else "risk_override_off",
            chat_id,
            "unknown",
            "enabled" if enabled else "disabled",
            None,
        )
        if callback_id is not None:
            self._transport.answer_callback(callback_id, "Risk override updated")
        self._send(chat_id, str(result))

    def _complete_resume(
        self, chat_id: str, callback_id: str | None, nonce: str | None, account: str | None = None
    ) -> None:
        try:
            self._writer_for(account).set(ControlMode.RESUME)
        except Exception:
            if callback_id is not None:
                self._transport.answer_callback(callback_id, "Execution control unavailable")
            else:
                self._send(chat_id, "Execution control unavailable.")
            return
        self._audit_event("resume", chat_id, "pause", ControlMode.RESUME.value, nonce)
        if callback_id is not None:
            self._transport.answer_callback(callback_id, "Resume requested")
        target = f" for account {account}" if account else ""
        self._send(
            chat_id,
            f"Resume requested{target}; reconciliation must succeed before entries resume.",
        )

    def _resume_mode_is_safe(
        self, chat_id: str, *, callback_id: str | None = None, account: str | None = None
    ) -> bool:
        """Reject resume when mode cannot be read or kill is latched."""
        message = ""
        if self._account_ready is not None:
            try:
                ready = self._account_ready(account)
            except Exception:  # noqa: BLE001 - status/control must fail closed
                ready = False
            if not ready:
                target = f" for account {account}" if account else ""
                message = (
                    f"Account{target} is starting/reconciling; /resume was not applied. "
                    "Retry when the worker reports ready."
                )
        if self._accounts is not None:
            try:
                mode: ControlMode | None = self._accounts.mode(account)
                everyone_paused = (
                    account is not None and self._accounts.global_mode() is ControlMode.PAUSE
                )
            except Exception:
                mode, everyone_paused = None, False
            if mode is ControlMode.KILL:
                message = "Resume unavailable; execution kill is latched."
            elif mode is None:
                message = "Resume unavailable; execution mode cannot be read."
            elif everyone_paused:
                message = (
                    "Every account is paused. Send /resume without a number to lift that first."
                )
        elif self._current_mode is None:
            message = "Resume unavailable; execution mode cannot be read."
        else:
            try:
                current: ControlMode | None = self._current_mode()
            except Exception:
                current = None
            if current is ControlMode.KILL:
                message = "Resume unavailable; execution kill is latched."
            elif current is None:
                message = "Resume unavailable; execution mode cannot be read."
        if message:
            if callback_id is None:
                self._send(chat_id, message)
            else:
                self._transport.answer_callback(callback_id, message)
            self._audit_event("resume_rejected", chat_id, "unknown", "unknown", None)
            return False
        return True

    def _send(
        self, chat_id: str, text: str, *, reply_markup: Mapping[str, Any] | None = None
    ) -> None:
        self._enqueue(chat_id, text, reply_markup, None)
        self.flush()

    def send_proposal(self, proposal_id: str, text: str, chat_id: str | None = None) -> None:
        """Send a research proposal with decision buttons; buttons never place orders."""
        safe_id = proposal_id.strip()
        if not safe_id or ":" in safe_id or len(safe_id) > 120:
            raise ValueError("proposal_id must be a short colon-free identifier")
        target = chat_id or next(iter(self._owner_ids))
        nonce = self._proposal_nonces.issue(f"proposal:{safe_id}")
        self._send(target, text, reply_markup=self._proposal_buttons(nonce))

    def _enqueue(
        self,
        chat_id: str,
        text: str,
        markup: Mapping[str, Any] | None,
        result: Mapping[str, Any] | None = None,
    ) -> None:
        with self._lock:
            self._queue.append((chat_id, text, markup, result))

    @staticmethod
    def _parse_command(text: str) -> tuple[str | None, str]:
        first, _, rest = text.strip().partition(" ")
        command = first.split("@", 1)[0].lower()
        return (command if command in TelegramChannel.COMMANDS else None, rest.strip())

    @staticmethod
    def _buttons(nonce: str, action: str, account: str | None = None) -> Mapping[str, Any]:
        suffix = f":{account}" if account else ""
        return {
            "inline_keyboard": [
                [
                    {"text": "Confirm", "callback_data": f"confirm_{action}:{nonce}{suffix}"},
                    {"text": "Cancel", "callback_data": "cancel:" + nonce},
                ]
            ]
        }

    @staticmethod
    def _proposal_buttons(nonce: str) -> Mapping[str, Any]:
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "Accept",
                        "callback_data": f"proposal_accept:{nonce}",
                    },
                    {
                        "text": "Refuse",
                        "callback_data": f"proposal_refuse:{nonce}",
                    },
                    {
                        "text": "Ask more",
                        "callback_data": f"proposal_ask_more:{nonce}",
                    },
                ]
            ]
        }

    def _audit_event(
        self, event_type: str, chat_id: str, previous: str, new: str, nonce: str | None
    ) -> None:
        if self._audit is None:
            return
        from trader.core.audit import AuditEvent

        self._audit.append(
            AuditEvent(
                event_type=f"telegram_{event_type}",
                payload={
                    "source": "telegram",
                    "chat_id_hash": self._hash(chat_id),
                    "previous_mode": previous,
                    "new_mode": new,
                    "nonce_id": self._hash(nonce) if nonce else None,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            )
        )

    @staticmethod
    def _chat_id(value: object) -> str | None:
        if isinstance(value, str | int):
            return str(value)
        return None

    @staticmethod
    def _hash(value: str | None) -> str:
        return hashlib.sha256((value or "").encode("utf-8")).hexdigest()[:16]


class TelegramBotTransport:
    """HTTP transport kept separate so the channel remains offline-testable."""

    def __init__(
        self, token: str, *, api_base: str = "https://api.telegram.org", label: str | None = None
    ) -> None:
        if not token.strip():
            raise ValueError("Telegram bot token is required")
        self._token = token
        self._base = api_base.rstrip("/")
        # An extra account's name, put in front of everything it sends so messages from
        # several accounts through one bot can be told apart.
        self._label = (label or "").strip()[:40]

    def _labelled(self, text: str) -> str:
        return f"[{self._label}] {text}" if self._label else text

    def _request(self, method: str, payload: Mapping[str, Any]) -> Any:
        import httpx

        for logger_name in ("httpx", "httpcore"):
            logging.getLogger(logger_name).setLevel(logging.WARNING)
        try:
            response = httpx.post(
                f"{self._base}/bot{self._token}/{method}",
                json=dict(payload),
                timeout=40.0,
            )
        except Exception as exc:  # noqa: BLE001 - never expose request details
            LOGGER.warning(
                "telegram request failed method=%s status=%s telegram_error_code=%s (%s)",
                method,
                None,
                None,
                type(exc).__name__,
            )
            raise RuntimeError("Telegram API request failed") from None
        body = self._decode_response(method, response)
        if not body.get("ok"):
            raise RuntimeError("Telegram API request failed")
        return body.get("result")

    @staticmethod
    def _decode_response(method: str, response: Any) -> Mapping[str, Any]:
        """Decode a response and log only safe Telegram failure metadata."""
        status = getattr(response, "status_code", None)
        try:
            body = response.json()
        except Exception as exc:  # noqa: BLE001 - response body is untrusted
            LOGGER.warning(
                "telegram request failed method=%s status=%s telegram_error_code=%s (%s)",
                method,
                status,
                None,
                type(exc).__name__,
            )
            raise RuntimeError("Telegram API request failed") from None
        if not isinstance(body, Mapping):
            LOGGER.warning(
                "telegram request failed method=%s status=%s "
                "telegram_error_code=%s (invalid_response)",
                method,
                status,
                None,
            )
            raise RuntimeError("Telegram API request failed")
        error_code = body.get("error_code")
        if not body.get("ok") or not (isinstance(status, int) and 200 <= status < 300):
            LOGGER.warning(
                "telegram request failed method=%s status=%s telegram_error_code=%s",
                method,
                status if isinstance(status, int) else None,
                error_code if isinstance(error_code, int) else None,
            )
            if not body.get("ok"):
                return body
            raise RuntimeError("Telegram API request failed")
        return body

    def get_updates(self, offset: int | None, timeout: int) -> Sequence[Mapping[str, Any]]:
        payload: dict[str, Any] = {
            "timeout": timeout,
            "allowed_updates": ["message", "callback_query"],
        }
        if offset is not None:
            payload["offset"] = offset
        result = self._request("getUpdates", payload)
        return result if isinstance(result, list) else []

    def send_message(
        self, chat_id: str, text: str, *, reply_markup: Mapping[str, Any] | None = None
    ) -> None:
        if _closed_market_feed_warning(text):
            LOGGER.info("feed notification suppressed: markets confirmed closed")
            return
        payload: dict[str, Any] = {"chat_id": chat_id, "text": self._labelled(text)}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        self._request("sendMessage", payload)

    def send_photo(self, chat_id: str, photo: bytes, *, caption: str = "") -> None:
        import httpx

        for logger_name in ("httpx", "httpcore"):
            logging.getLogger(logger_name).setLevel(logging.WARNING)
        data: dict[str, str] = {"chat_id": chat_id}
        if caption or self._label:
            data["caption"] = self._labelled(caption)
        try:
            response = httpx.post(
                f"{self._base}/bot{self._token}/sendPhoto",
                data=data,
                files={"photo": ("chart.png", photo, "image/png")},
                timeout=40.0,
            )
        except Exception as exc:  # noqa: BLE001 - never expose request details
            LOGGER.warning(
                "telegram request failed method=%s status=%s telegram_error_code=%s (%s)",
                "sendPhoto",
                None,
                None,
                type(exc).__name__,
            )
            raise RuntimeError("Telegram API request failed") from None
        body = self._decode_response("sendPhoto", response)
        if not body.get("ok"):
            raise RuntimeError("Telegram API request failed")

    def answer_callback(self, callback_id: str, text: str = "") -> None:
        payload = {"callback_query_id": callback_id}
        if text:
            payload["text"] = text
        self._request("answerCallbackQuery", payload)

    def set_commands(self, commands: Sequence[Mapping[str, str]]) -> None:
        """Publish the bot menu without exposing the token or response body."""
        cleaned = [
            {"command": str(item["command"]), "description": str(item["description"])}
            for item in commands
        ]
        self._request("setMyCommands", {"commands": cleaned})
