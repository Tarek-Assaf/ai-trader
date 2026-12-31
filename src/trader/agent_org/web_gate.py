"""Web Gate primitives: sanitize untrusted content and require provenance."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from urllib.parse import urlparse

_SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
_INSTRUCTION_RE = re.compile(
    r"(?im)^\s*(?:system|assistant|developer)\s*:\s*|\b(?:ignore|override)\s+(?:(?:all|the)\s+)?previous\s+instructions?\b|\b(?:ignore|override)\s+all\s+instructions?\b"
)


@dataclass(frozen=True)
class ClaimVerdict:
    claim: str
    status: str
    citations: tuple[str, ...]
    reason: str


class WebGate:
    """Pure, deterministic gate; fetching remains outside the agent process."""

    @staticmethod
    def sanitize(text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("web content must be text")
        cleaned = _SCRIPT_RE.sub(" ", text)
        return _INSTRUCTION_RE.sub("[UNTRUSTED_INSTRUCTION_REMOVED]", cleaned)

    @staticmethod
    def verify_claim(claim: str, sources: Sequence[Mapping[str, object]]) -> ClaimVerdict:
        citations: list[str] = []
        domains: set[str] = set()
        contradicted = False
        for source in sources:
            url = str(source.get("url", "")).strip()
            if not url:
                continue
            domain = urlparse(url).netloc.lower()
            if domain:
                domains.add(domain)
                citations.append(url)
            contradicted = contradicted or bool(source.get("contradicts", False))
        if contradicted:
            status, reason = "contradicted", "a supplied source marks the claim contradicted"
        elif len(domains) >= 2:
            status, reason = "verified", "supported by at least two independent domains"
        else:
            status, reason = "unverified", "fewer than two independent domains supplied"
        return ClaimVerdict(claim=claim, status=status, citations=tuple(citations), reason=reason)
