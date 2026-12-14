"""Deterministic, read-only answers about discovery results and concepts."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

_CONCEPTS: Mapping[str, str] = {
    "break_of_structure": "A close through a known swing extreme in the current trend.",
    "change_of_character": (
        "A close through the opposite swing extreme that flips the observed trend."
    ),
    "liquidity_sweep": "A wick takes a known swing extreme and closes back inside it.",
    "fair_value_gap": "A three-candle imbalance where the first and third candle do not overlap.",
    "displacement": "A large, directional candle measured against a previously known ATR.",
    "order_block": (
        "The last opposite-colour candle before a displacement, used as a research zone."
    ),
    "equal_highs": "Two nearby confirmed swing highs that may represent resting liquidity.",
    "equal_lows": "Two nearby confirmed swing lows that may represent resting liquidity.",
    "compression": "A recent range that is small relative to its ATR yardstick.",
    "vwap": (
        "A volume-weighted average price; this project uses an equal-weight typical-price "
        "average when volume is unavailable."
    ),
    "ema": "An exponential moving average of price; its period is part of the tested event name.",
    "rsi": "A bounded momentum oscillator used here only as a measured research event.",
    "adx": "A trend-strength measure used here only as a measured research event.",
}
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_DEFAULT_GLOSSARY = Path(__file__).with_name("knowledge_glossary.json")


def _date(path: Path, payload: Any | None = None) -> str:
    if isinstance(payload, Mapping):
        for key in ("computed_at", "tested_at", "generated_at", "created_at", "date"):
            value = payload.get(key)
            if isinstance(value, str) and value:
                return value[:10]
    return "unknown date"


def _tokens(value: Any) -> set[str]:
    return set(_TOKEN_RE.findall(str(value).casefold()))


def _topic_parts(topic: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"\s+(?:and|or)\s+|[,/&]", topic, flags=re.I) if p.strip()]
    return parts or [topic]


def _record_matches(record: Mapping[str, Any], part: str) -> bool:
    query = _tokens(part)
    if not query:
        return False
    names = ("event", "name", "concept", "strategy", "cited_event", "origin")
    values = [record.get(key, "") for key in names]
    haystack = set().union(*(_tokens(value) for value in values))
    if query <= haystack:
        return True
    if query == {"vwap"}:
        joined = " ".join(str(value).casefold() for value in values)
        return "vwap_eq" in joined or "avwap_eq" in joined
    return False


def _records(payload: Any) -> Iterable[Mapping[str, Any]]:
    """Yield row-like mappings, never the root document or a large nested list."""
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, Mapping):
                yield item
    elif isinstance(payload, Mapping):
        for key in ("table", "events", "rows", "lessons", "strategies", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                yield from _records(value)
        for value in payload.values():
            if isinstance(value, Mapping) and any(k in value for k in ("event", "name", "concept")):
                yield value


def _record_text(record: Mapping[str, Any]) -> str:
    preferred = (
        "instrument",
        "symbol",
        "timeframe",
        "session",
        "horizon",
        "events",
        "count",
        "verdict",
        "years_positive",
        "years_positive_of_measured",
        "strategy",
        "name",
        "event",
        "cited_event",
        "origin",
    )
    parts: list[str] = []
    for key in preferred:
        if key in record and not isinstance(record[key], (Mapping, list)):
            parts.append(f"{key}={record[key]}")
    return "; ".join(parts) or "record available"


class KnowledgeHandler:
    """Answer a question from local read-only files; no broker access."""

    def __init__(
        self, state_dir: str | Path | None = None, glossary: str | Path | None = None
    ) -> None:
        if state_dir is None:
            state_dir = os.environ.get("DISCOVERY_STATE_DIR") or "/workspace/state/discovery"
        self.state_dir = Path(state_dir)
        self.glossary = Path(glossary) if glossary is not None else _DEFAULT_GLOSSARY

    def __call__(self, topic: str, kind: str = "knowledge_question") -> str:
        clean = " ".join(str(topic).strip().split())[:64]
        return (
            self._glossary_answer(clean)
            if kind == "learning_question"
            else self._knowledge_answer(clean)
        )

    def _files(self) -> list[Path]:
        paths: list[Path] = []
        for path in (
            self.state_dir / "market_study.json",
            self.state_dir / "reports" / "latest.md",
            self.state_dir / "yearboard.md",
            self.state_dir / "lessons.json",
            self.state_dir / "lessons.md",
            self.state_dir / "memory.json",
            self.state_dir / "discovery_memory.json",
        ):
            if path.is_file():
                paths.append(path)
        return paths

    def _knowledge_answer(self, topic: str) -> str:
        parts = _topic_parts(topic or "recent")
        sections: list[str] = []
        omitted = 0
        searched = self._files()
        for path in searched:
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            payload: Any | None = None
            if path.suffix == ".json":
                try:
                    payload = json.loads(raw)
                except (TypeError, ValueError):
                    pass
            rows: list[str] = []
            if payload is not None:
                for row in _records(payload):
                    if any(_record_matches(row, part) for part in parts):
                        rows.append(_record_text(row))
            else:
                rows = [
                    line.strip()
                    for line in raw.splitlines()
                    if any(part.casefold() in line.casefold() for part in parts)
                ]
            if rows:
                if len(rows) > 8:
                    omitted += len(rows) - 8
                sections.append(
                    f"Source: {path.name} ({_date(path, payload)})\n"
                    + "\n".join(f"- {r}" for r in rows[:8])
                )
        if not sections:
            names = ", ".join(path.name for path in searched) or "the discovery files (unavailable)"
            return (
                f"I have not tested {topic or 'recent'}; I have not tested that. Searched: {names}."
            )
        if any(part.casefold() == "vwap" for part in parts):
            sections.append(
                "HistData has no volume: this is an equal-weight average, not true VWAP."
            )
        answer = f"What I found for {topic or 'recent'}:\n\n" + "\n\n".join(sections)
        if omitted:
            answer += f"\n\n{omitted} additional matching rows were left out."
        return answer[:3490]

    def _glossary_answer(self, topic: str) -> str:
        definitions: dict[str, str] = dict(_CONCEPTS)
        if self.glossary.is_file():
            try:
                data = json.loads(self.glossary.read_text(encoding="utf-8"))
                if isinstance(data, Mapping):
                    definitions.update({str(k): str(v) for k, v in data.items()})
            except (OSError, TypeError, ValueError):
                pass
        query = _tokens(topic)
        for candidate, definition in definitions.items():
            if _tokens(candidate) == query:
                return (
                    f"{topic}: {definition}\nSource: fixed concept glossary ({self.glossary.name})."
                )
        return f"{topic} is not in the glossary."


def answer_knowledge(topic: str, kind: str = "knowledge_question") -> str:
    return KnowledgeHandler()(topic, kind)
