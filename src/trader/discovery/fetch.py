"""Fetch public web pages for the research step.  Everything returned is untrusted text."""

from __future__ import annotations

import ipaddress
import re
import socket
import urllib.error
import urllib.request
from collections.abc import Callable
from html import unescape
from urllib.parse import urlparse

MAX_BYTES = 1_000_000
TIMEOUT_SECONDS = 15.0
_TAGS = re.compile(r"<(script|style)\b.*?</\1>|<[^>]+>", re.IGNORECASE | re.DOTALL)
_SPACE = re.compile(r"\s+")


class FetchRefused(RuntimeError):
    """The address is not a public https page, or the response is not usable text."""


Resolver = Callable[[str], list[str]]


def _resolve(host: str) -> list[str]:
    try:
        return [item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    except OSError as exc:
        raise FetchRefused("host could not be resolved") from exc


def check_public_https(url: str, resolver: Resolver = _resolve) -> str:
    """Return the url when it is an https page on a public address; raise otherwise."""
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise FetchRefused("only plain https pages are read")
    if parsed.port not in (None, 443):
        raise FetchRefused("only the standard https port is read")
    for address in resolver(host):
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise FetchRefused("address is not public")
    return url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:  # type: ignore[override]
        return None


class SafeFetcher:
    """GET public https text with a size and time cap, no redirects, no credentials."""

    def __init__(self, resolver: Resolver = _resolve, *, timeout: float = TIMEOUT_SECONDS) -> None:
        self._resolver = resolver
        self._timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirect)

    def get_text(self, url: str) -> str:
        check_public_https(url, self._resolver)
        request = urllib.request.Request(  # noqa: S310 - scheme checked above
            url, headers={"User-Agent": "ai-trader-research/1.0", "Accept": "text/*,application/*"}
        )
        try:
            with self._opener.open(request, timeout=self._timeout) as response:  # noqa: S310
                kind = (response.headers.get("Content-Type") or "").lower()
                if not any(part in kind for part in ("text", "json", "xml")):
                    raise FetchRefused("not a text page")
                raw = response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as exc:
            raise FetchRefused(f"page returned {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise FetchRefused("page could not be read") from exc
        if len(raw) > MAX_BYTES:
            raise FetchRefused("page is too large")
        return raw.decode("utf-8", errors="replace")


def page_text(html: str, *, limit: int = 2500) -> str:
    """Plain text of a page, bounded; tags and scripts are dropped."""
    return _SPACE.sub(" ", unescape(_TAGS.sub(" ", html))).strip()[:limit]
