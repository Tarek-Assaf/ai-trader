"""Research sources that need no API key: arXiv and OpenAlex."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET  # noqa: S405 - size-capped text from fixed hosts
from datetime import UTC, datetime
from typing import Protocol
from urllib.parse import quote_plus

from trader.discovery.fetch import FetchRefused, SafeFetcher, page_text
from trader.discovery.models import ResearchDocument

_ATOM = "{http://www.w3.org/2005/Atom}"
_SAFE_QUERY = re.compile(r"[^A-Za-z0-9 \-+_.,:/]")


class TextFetcher(Protocol):
    def get_text(self, url: str) -> str: ...


def clean_query(query: str) -> str:
    return _SAFE_QUERY.sub(" ", query)[:120].strip()


class ArxivSource:
    """Quantitative-finance papers, searched with the agent's own query."""

    name = "arxiv"

    def __init__(self, fetcher: TextFetcher | None = None, *, per_query: int = 4) -> None:
        self._fetcher: TextFetcher = fetcher or SafeFetcher()
        self._per_query = per_query

    def search(self, query: str) -> list[ResearchDocument]:
        q = clean_query(query)
        if not q:
            return []
        url = (
            "https://export.arxiv.org/api/query?search_query="
            f"all:{quote_plus(q)}&start=0&max_results={self._per_query}&sortBy=relevance"
        )
        try:
            root = ET.fromstring(self._fetcher.get_text(url))  # noqa: S314
        except (FetchRefused, ET.ParseError):
            return []
        now = datetime.now(UTC)
        found: list[ResearchDocument] = []
        for entry in root.findall(f"{_ATOM}entry"):
            link = (entry.findtext(f"{_ATOM}id") or "").strip()
            title = _SPACE(entry.findtext(f"{_ATOM}title"))
            summary = _SPACE(entry.findtext(f"{_ATOM}summary"))
            if link.startswith("http") and title:
                found.append(
                    ResearchDocument(
                        source=self.name,
                        url=link.replace("http://", "https://", 1),
                        title=title[:300],
                        summary=summary[:2500],
                        retrieved_at=now,
                    )
                )
        return found


class OpenAlexSource:
    """Broader scholarly search (journals, working papers) from OpenAlex."""

    name = "openalex"

    def __init__(self, fetcher: TextFetcher | None = None, *, per_query: int = 4) -> None:
        self._fetcher: TextFetcher = fetcher or SafeFetcher()
        self._per_query = per_query

    def search(self, query: str) -> list[ResearchDocument]:
        q = clean_query(query)
        if not q:
            return []
        url = (
            f"https://api.openalex.org/works?search={quote_plus(q)}"
            f"&per-page={self._per_query}&select=id,doi,title,abstract_inverted_index"
        )
        try:
            payload = json.loads(self._fetcher.get_text(url))
        except (FetchRefused, ValueError):
            return []
        now = datetime.now(UTC)
        found: list[ResearchDocument] = []
        for work in payload.get("results", []) if isinstance(payload, dict) else []:
            title = _SPACE(work.get("title"))
            link = str(work.get("doi") or work.get("id") or "")
            if title and link.startswith("http"):
                found.append(
                    ResearchDocument(
                        source=self.name,
                        url=link,
                        title=title[:300],
                        summary=_abstract(work.get("abstract_inverted_index"))[:2500],
                        retrieved_at=now,
                    )
                )
        return found


class PageSource:
    """One public page the planner named (blog, docs, forum thread)."""

    name = "web"

    def __init__(self, fetcher: TextFetcher | None = None) -> None:
        self._fetcher: TextFetcher = fetcher or SafeFetcher()

    def read(self, url: str) -> ResearchDocument | None:
        try:
            text = self._fetcher.get_text(url)
        except FetchRefused:
            return None
        title = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
        return ResearchDocument(
            source=self.name,
            url=url,
            title=_SPACE(title.group(1) if title else url)[:300],
            summary=page_text(text),
            retrieved_at=datetime.now(UTC),
        )


def _SPACE(value: object) -> str:  # noqa: N802 - tiny local helper
    return " ".join(str(value or "").split())


def _abstract(index: object) -> str:
    if not isinstance(index, dict):
        return ""
    words: dict[int, str] = {}
    for word, positions in index.items():
        if isinstance(positions, list):
            for position in positions:
                if isinstance(position, int):
                    words[position] = str(word)
    return " ".join(words[key] for key in sorted(words))
