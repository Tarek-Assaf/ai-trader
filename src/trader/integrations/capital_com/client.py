"""Read-only Capital.com REST client for Phase 1 market data."""

from __future__ import annotations

import hashlib
import logging
import random
import threading
import time
import weakref
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from contextvars import ContextVar
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from enum import StrEnum
from typing import Any
from urllib.parse import quote

import httpx
from pydantic import SecretStr

from trader.core.settings import EnvironmentSettings
from trader.integrations.capital_com.rate_limit import RateLimiter, limiter_from_settings

_LOG = logging.getLogger(__name__)
_BASE_URLS = {
    "demo": "https://demo-api-capital.backend-capital.com/api/v1/",
    "live": "https://api-capital.backend-capital.com/api/v1/",
}
_RESOLUTIONS = frozenset(
    {"MINUTE", "MINUTE_5", "MINUTE_15", "MINUTE_30", "HOUR", "HOUR_4", "DAY", "WEEK"}
)
_MAX_429_ATTEMPTS = 4
_MAX_TRANSPORT_ATTEMPTS = 3
_TRANSPORT_RETRY_BASE_SECONDS = 1.0
_KEEPALIVE_SECONDS = 300.0
_SHARED_SESSION_LOCK = threading.RLock()
_SHARED_SESSIONS: dict[tuple[str, str, object], dict[str, object]] = {}
_OPERATION_CLASSES = frozenset(
    {"entry", "retry", "snapshot_recovery", "protective_stop", "partial_exit"}
)


@dataclass(frozen=True, slots=True)
class OrderTimingContext:
    """Sanitized correlation fields carried by broker timing log rows."""

    cycle_id: str
    client_order_id: str | None
    operation_class: str


_ORDER_TIMING_CONTEXT: ContextVar[OrderTimingContext | None] = ContextVar(
    "capital_order_timing_context", default=None
)


_NO_PRICES_CODE = "error.prices.not-found"


@contextmanager
def order_timing_context(
    client_order_id: str | None,
    *,
    cycle_id: str | None = None,
    operation_class: str | None = None,
) -> Iterator[None]:
    """Correlate timing rows without adding identifiers to broker requests.

    Nested calls inherit the parent cycle and operation class.  This allows the
    manager's parent cycle to survive the client-level open/confirm contexts.
    """
    parent = _ORDER_TIMING_CONTEXT.get()
    resolved_class = operation_class or (parent.operation_class if parent else "entry")
    if resolved_class not in _OPERATION_CLASSES:
        raise ValueError(f"unknown timing operation class: {resolved_class}")
    resolved_cycle = (
        cycle_id
        or (parent.cycle_id if parent else None)
        or client_order_id
        or "system:capital_request"
    )
    resolved_client_order_id = (
        client_order_id if client_order_id is not None
        else (parent.client_order_id if parent else None)
    )
    context = OrderTimingContext(resolved_cycle, resolved_client_order_id, resolved_class)
    ctx_reset = _ORDER_TIMING_CONTEXT.set(context)
    try:
        yield
    finally:
        _ORDER_TIMING_CONTEXT.reset(ctx_reset)


def current_order_timing_context() -> OrderTimingContext | None:
    """Return the current sanitized timing context for adapter log rows."""
    return _ORDER_TIMING_CONTEXT.get()


class CapitalComError(RuntimeError):
    """Sanitized API error; deliberately excludes response bodies and headers."""

    def __init__(
        self,
        status_code: int | None,
        path: str,
        *,
        error_code: str | None = None,
        attempt: int | None = None,
        retry_after: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.path = path
        self.error_code = error_code
        self.attempt = attempt
        self.retry_after = retry_after
        status = f"HTTP {status_code}" if status_code is not None else "transport error"
        super().__init__(f"Capital.com {status} for {path}")


class Resolution(StrEnum):
    """Documented native Capital.com historical resolutions."""

    MINUTE = "MINUTE"
    MINUTE_5 = "MINUTE_5"
    MINUTE_15 = "MINUTE_15"
    MINUTE_30 = "MINUTE_30"
    HOUR = "HOUR"
    HOUR_4 = "HOUR_4"
    DAY = "DAY"
    WEEK = "WEEK"


class CapitalComClient:
    """Synchronous, read-only REST API client.

    The client does not implement order endpoints. Credentials are accepted only
    as SecretStr values from EnvironmentSettings and never included in errors.
    """

    def __init__(
        self,
        settings: EnvironmentSettings,
        *,
        limiter: RateLimiter | None = None,
        http_client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[float], float] | None = None,
    ) -> None:
        api_key = self._secret(settings.capital_api_key, "CAPITAL_API_KEY")
        identifier = self._secret(settings.capital_identifier, "CAPITAL_IDENTIFIER")
        password = self._secret(settings.capital_api_password, "CAPITAL_API_PASSWORD")
        self._api_key = api_key
        self._identifier = identifier
        self._password = password
        self._base_url = _BASE_URLS[settings.broker_env]
        credential_digest = hashlib.sha256(f"{api_key}\0{identifier}".encode()).hexdigest()
        # Keep sessions shared for clients that use the same HTTP transport, but do
        # not key by ``id(http_client)``.  Object ids can be reused after a test or
        # short-lived client is collected, which can attach a stale CST/token pair
        # to a new transport and make the first request look unauthorized.
        transport_scope: object = weakref.ref(http_client) if http_client is not None else "default"
        self._session_cache_key = (self._base_url, credential_digest, transport_scope)
        self._limiter = limiter
        if self._limiter is None:
            redis_url = (
                settings.redis_url.get_secret_value() if settings.redis_url is not None else None
            )
            self._limiter = limiter_from_settings(
                redis_url, api_key, embedded_redis=settings.role == "all"
            )
        self._http = http_client or httpx.Client(
            base_url=self._base_url,
            timeout=httpx.Timeout(15.0, connect=5.0),
        )
        self._owns_http = http_client is None
        self._sleep = sleep
        self._jitter = jitter or (lambda base: random.uniform(0.0, base * 0.25))
        self._session_lock = threading.RLock()
        self._connection_ids_lock = threading.Lock()
        self._connection_ids: set[int] = set()
        self._cst: str | None = None
        self._security_token: str | None = None

    def _invalidate_session(self) -> None:
        with self._session_lock:
            old_tokens = (self._cst, self._security_token)
            self._cst = None
            self._security_token = None
            with _SHARED_SESSION_LOCK:
                shared = _SHARED_SESSIONS.get(self._session_cache_key)
                if shared is not None and (shared.get("cst"), shared.get("token")) == old_tokens:
                    _SHARED_SESSIONS.pop(self._session_cache_key, None)

    def _mark_ping(self) -> None:
        with _SHARED_SESSION_LOCK:
            shared = _SHARED_SESSIONS.get(self._session_cache_key)
            if shared is not None:
                shared["last_ping"] = time.monotonic()

    def _keepalive_due(self) -> bool:
        with _SHARED_SESSION_LOCK:
            shared = _SHARED_SESSIONS.get(self._session_cache_key)
            if shared is None:
                return False
            last_ping = shared.get("last_ping")
            return (
                not isinstance(last_ping, float)
                or time.monotonic() - last_ping >= _KEEPALIVE_SECONDS
            )

    @staticmethod
    def _secret(value: SecretStr | None, name: str) -> str:
        if value is None or not value.get_secret_value():
            raise ValueError(f"{name} must be configured in the environment")
        return value.get_secret_value()

    @property
    def environment(self) -> str:
        """Return the selected environment name without revealing credentials."""
        return "demo" if "demo-api-capital" in self._base_url else "live"

    def close(self) -> None:
        """Close the underlying HTTP connection pool when owned by this client."""
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> CapitalComClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _send(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str | int | float | bool | None] | None = None,
        json: Mapping[str, object] | None = None,
        headers: Mapping[str, str] | None = None,
        session_request: bool = False,
        history: bool = False,
        retry_429: bool = True,
        timing_label: str | None = None,
    ) -> httpx.Response:
        assert self._limiter is not None
        max_attempts = max(_MAX_429_ATTEMPTS, _MAX_TRANSPORT_ATTEMPTS)
        transport_attempt = 0
        for attempt in range(1, max_attempts + 1):
            timing_enabled = timing_label in {"open", "confirm"}
            limiter_before = time.time() * 1000 if timing_enabled else 0.0
            limiter_started = time.perf_counter() if timing_enabled else 0.0
            self._limiter.acquire(session=session_request, history=history)
            limiter_finished = time.perf_counter() if timing_enabled else 0.0
            limiter_after = time.time() * 1000 if timing_enabled else 0.0
            request_started = time.perf_counter() if timing_enabled else 0.0
            request_sent = time.time() * 1000 if timing_enabled else 0.0
            try:
                response = self._http.request(
                    method, f"{self._base_url}{path}", params=params, json=json, headers=headers
                )
                response_received = time.time() * 1000 if timing_enabled else 0.0
                request_finished = time.perf_counter() if timing_enabled else 0.0
                if timing_enabled:
                    stream = response.extensions.get("network_stream")
                    connection_state = "unknown"
                    if stream is not None:
                        stream_id = id(stream)
                        with self._connection_ids_lock:
                            connection_state = (
                                "reused" if stream_id in self._connection_ids else "new"
                            )
                            self._connection_ids.add(stream_id)
                            if len(self._connection_ids) > 256:
                                self._connection_ids.clear()
                                self._connection_ids.add(stream_id)
                    timing_context = _ORDER_TIMING_CONTEXT.get() or OrderTimingContext(
                        "system:capital_request", None, "snapshot_recovery"
                    )
                    _LOG.info(
                        "capital request timing op=%s thread=%s attempt=%s "
                        "cycle_id=%s client_order_id=%s operation_class=%s "
                        "limiter_before_ms=%.1f limiter_after_ms=%.1f "
                        "request_sent_ms=%.1f response_received_ms=%.1f "
                        "limiter_wait_ms=%.1f http_roundtrip_ms=%.1f "
                        "total_ms=%.1f connection=%s status=%s",
                        timing_label,
                        threading.current_thread().name,
                        attempt,
                        timing_context.cycle_id,
                        timing_context.client_order_id or "null",
                        timing_context.operation_class,
                        limiter_before,
                        limiter_after,
                        request_sent,
                        response_received,
                        (limiter_finished - limiter_started) * 1000,
                        (request_finished - request_started) * 1000,
                        (request_finished - limiter_started) * 1000,
                        connection_state,
                        response.status_code,
                    )
            except httpx.HTTPError as exc:
                transport_attempt += 1
                _LOG.warning(
                    "Capital.com transport error for %s (%s), attempt %s/%s",
                    path,
                    type(exc).__name__,
                    transport_attempt,
                    _MAX_TRANSPORT_ATTEMPTS,
                )
                if transport_attempt >= _MAX_TRANSPORT_ATTEMPTS:
                    raise CapitalComError(None, path, attempt=transport_attempt) from None
                base = _TRANSPORT_RETRY_BASE_SECONDS * (2 ** (transport_attempt - 1))
                self._sleep(max(0.0, base + self._jitter(base)))
                continue
            if response.status_code == 401 and not session_request:
                return response
            if response.status_code != 429 or not retry_429 or attempt == _MAX_429_ATTEMPTS:
                if response.status_code >= 400:
                    _LOG.warning(
                        "Capital.com request failed: %s returned HTTP %s",
                        path,
                        response.status_code,
                    )
                    raise CapitalComError(
                        response.status_code,
                        path,
                        error_code=self._response_error_code(response),
                        attempt=attempt,
                        retry_after=response.headers.get("Retry-After"),
                    )
                return response
            delay = self._retry_delay(response, attempt)
            self._sleep(delay)
        raise AssertionError("unreachable")

    def _retry_delay(self, response: httpx.Response, attempt: int) -> float:
        retry_after = response.headers.get("Retry-After", "").strip()
        if retry_after:
            try:
                return max(0.0, float(retry_after))
            except ValueError:
                try:
                    retry_at = float(parsedate_to_datetime(retry_after).timestamp())
                    return max(0.0, retry_at - time.time())
                except (TypeError, ValueError, OverflowError):
                    pass
        base = float(2 ** (attempt - 1))
        return max(0.0, base + self._jitter(base))

    @staticmethod
    def _response_error_code(response: httpx.Response) -> str | None:
        """Extract only Capital.com's non-secret errorCode diagnostic."""
        try:
            payload = response.json()
        except ValueError:
            return None
        if not isinstance(payload, Mapping):
            return None
        error_code = payload.get("errorCode")
        return error_code if isinstance(error_code, str) else None

    def _open_session(self) -> None:
        with self._session_lock:
            if self._cst and self._security_token:
                return
            with _SHARED_SESSION_LOCK:
                shared = _SHARED_SESSIONS.get(self._session_cache_key)
                if shared is not None:
                    shared_cst, shared_token = shared.get("cst"), shared.get("token")
                    if isinstance(shared_cst, str) and isinstance(shared_token, str):
                        self._cst, self._security_token = shared_cst, shared_token
                        return
                response = self._send(
                    "POST",
                    "session",
                    json={"identifier": self._identifier, "password": self._password},
                    headers={"X-CAP-API-KEY": self._api_key},
                    session_request=True,
                )
                response_cst = response.headers.get("CST")
                response_token = response.headers.get("X-SECURITY-TOKEN")
                if not response_cst or not response_token:
                    raise CapitalComError(response.status_code, "session")
                self._cst, self._security_token = response_cst, response_token
                _SHARED_SESSIONS[self._session_cache_key] = {
                    "cst": response_cst,
                    "token": response_token,
                    "last_ping": time.monotonic(),
                }

    def _auth_headers(self) -> dict[str, str]:
        self._open_session()
        assert self._cst is not None and self._security_token is not None
        return {"CST": self._cst, "X-SECURITY-TOKEN": self._security_token}

    def renew_session(self) -> None:
        """Discard the current session and create a fresh bounded session.

        The caller uses this after a transport or keepalive failure.  Session
        requests retain the client's existing rate limiter and 429 backoff;
        no credentials or response bodies are included in diagnostics.
        """
        self._invalidate_session()
        self._open_session()

    def warm_session(self) -> None:
        """Warm the shared authenticated session before concurrent order calls.

        Batch callers still validate every broker receipt and confirmation.  This
        only moves the one-time session setup out of the three worker threads so
        they do not queue behind the session lock on the first order.
        """

        self._auth_headers()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str | int | float | bool | None] | None = None,
        history: bool = False,
    ) -> Any:
        if method != "GET":
            raise ValueError("read-only CapitalComClient supports GET requests only")
        for auth_attempt in range(2):
            headers = self._auth_headers()
            if path != "ping" and self._keepalive_due():
                keepalive = self._send("GET", "ping", headers=headers)
                if keepalive.status_code == 401:
                    self._invalidate_session()
                    continue
                self._mark_ping()
            response = self._send(method, path, params=params, headers=headers, history=history)
            if response.status_code != 401:
                try:
                    return response.json()
                except ValueError:
                    raise CapitalComError(response.status_code, path) from None
            self._invalidate_session()
            if auth_attempt == 1:
                raise CapitalComError(
                    401,
                    path,
                    error_code=self._response_error_code(response),
                )
        raise AssertionError("unreachable")

    def ping(self) -> Mapping[str, Any]:
        """Ping the active session and return the server response."""
        payload = self._request("GET", "ping")
        if not isinstance(payload, Mapping):
            raise CapitalComError(200, "ping")
        self._mark_ping()
        return payload

    def search_markets(self, search_term: str) -> list[Mapping[str, Any]]:
        """Search market names/symbols and return matching market objects."""
        term = search_term.strip()
        if not term:
            raise ValueError("search_term must not be empty")
        payload = self._request("GET", "markets", params={"searchTerm": term})
        markets = payload.get("markets") if isinstance(payload, Mapping) else None
        if not isinstance(markets, list):
            raise CapitalComError(200, "markets")
        return markets

    def market_details(self, epic: str) -> Mapping[str, Any]:
        """Fetch dealing rules and current market status for an epic."""
        payload = self._request("GET", f"markets/{quote(epic, safe='')}")
        if not isinstance(payload, Mapping):
            raise CapitalComError(200, "markets")
        return payload

    def account_info(self) -> Mapping[str, Any]:
        """Return the current account list; callers should avoid persisting PII."""
        payload = self._request("GET", "accounts")
        if not isinstance(payload, Mapping):
            raise CapitalComError(200, "accounts")
        return payload

    @staticmethod
    def _timestamp(value: datetime) -> str:
        if value.tzinfo is None:
            raise ValueError("price history timestamps must be timezone-aware")
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S")

    def iter_price_history(
        self,
        epic: str,
        resolution: Resolution | str,
        start: datetime,
        end: datetime,
        *,
        page_size: int = 1000,
        max_pages: int = 100,
        max_window: timedelta = timedelta(hours=12),
    ) -> Iterator[Mapping[str, Any]]:
        """Yield historical candles, paging forward in bounded requests.

        Each request covers at most ``max_window`` (Capital.com answers a wider range with
        ``error.invalid.max.daterange``), so a gap over a weekend is read in several windows.
        """
        resolution_value = str(resolution)
        if resolution_value not in _RESOLUTIONS:
            raise ValueError(f"unsupported Capital.com resolution: {resolution_value}")
        if page_size < 1 or page_size > 1000:
            raise ValueError("page_size must be between 1 and 1000")
        if max_pages < 1:
            raise ValueError("max_pages must be positive")
        if max_window <= timedelta(0):
            raise ValueError("max_window must be positive")
        cursor = start
        end_utc = end.astimezone(UTC) if end.tzinfo else None
        if end_utc is None or start.tzinfo is None:
            raise ValueError("price history timestamps must be timezone-aware")
        if cursor.astimezone(UTC) > end_utc:
            raise ValueError("start must not be after end")
        seen: set[str] = set()
        path = f"prices/{quote(epic, safe='')}"
        for _ in range(max_pages):
            window_end = min(end_utc, cursor.astimezone(UTC) + max_window)
            try:
                payload = self._request(
                    "GET",
                    path,
                    params={
                        "resolution": resolution_value,
                        "from": self._timestamp(cursor),
                        "to": self._timestamp(window_end),
                        "max": page_size,
                    },
                    history=True,
                )
            except CapitalComError as exc:
                # Capital.com answers a window with no candles (a closed market) with 404.
                if exc.status_code != 404 or exc.error_code != _NO_PRICES_CODE:
                    raise
                payload = {"prices": []}
            prices = payload.get("prices") if isinstance(payload, Mapping) else None
            if not isinstance(prices, list):
                raise CapitalComError(200, path)
            if not prices:
                if window_end >= end_utc:
                    return
                cursor = window_end + timedelta(seconds=1)
                continue
            last_stamp: datetime | None = None
            for candle in prices:
                if not isinstance(candle, Mapping):
                    raise CapitalComError(200, path)
                stamp_text = candle.get("snapshotTimeUTC") or candle.get("snapshotTime")
                if not isinstance(stamp_text, str):
                    raise CapitalComError(200, path)
                try:
                    stamp = datetime.fromisoformat(stamp_text.replace("Z", "+00:00"))
                except ValueError:
                    raise CapitalComError(200, path) from None
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=UTC)
                stamp = stamp.astimezone(UTC)
                last_stamp = stamp if last_stamp is None or stamp > last_stamp else last_stamp
                key = stamp.isoformat()
                if key not in seen:
                    seen.add(key)
                    yield candle
            if len(prices) < page_size:
                if window_end >= end_utc:
                    return
                cursor = window_end + timedelta(seconds=1)
                continue
            if last_stamp is None:
                return
            next_cursor = last_stamp + timedelta(seconds=1)
            if next_cursor <= cursor.astimezone(UTC):
                raise CapitalComError(200, path)
            cursor = next_cursor
            if cursor > end_utc:
                return
        raise CapitalComError(200, path)
