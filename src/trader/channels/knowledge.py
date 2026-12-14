"""Deterministic, read-only answers about discovery results and concepts.

The language model may classify a question, but it never supplies the figures in
the answer.  This module reads the files written by discovery and renders short
answers from their contents.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping
from datetime import datetime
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
        "A volume-weighted average price; HistData studies use an equal-weight "
        "typical-price average when volume is unavailable."
    ),
    "ema": "An exponential moving average of price; its period is part of the tested event name.",
    "rsi": "A bounded momentum oscillator used here only as a measured research event.",
    "adx": "A trend-strength measure used here only as a measured research event.",
}


def _date(path: Path, payload: Any | None = None) -> str:
    if isinstance(payload, Mapping):
        for key in ("generated_at", "tested_at", "created_at", "date"):
            value = payload.get(key)
            if isinstance(value, str) and value:
                return value[:10]
    try:
        return datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
    except OSError:
        return "unknown date"


def _contains(value: Any, topic: str) -> bool:
    haystack = str(value).casefold().replace(" ", "_")
    tokens = [
        token for token in topic.casefold().replace("-", "_").replace(" ", "_").split("_") if token
    ]
    return bool(tokens) and all(token in haystack for token in tokens)


def _matching_records(value: Any, topic: str, *, limit: int = 8) -> list[str]:
    """Collect compact JSON records containing the topic, without inventing numbers."""
    found: list[str] = []

    def visit(item: Any) -> None:
        if len(found) >= limit:
            return
        if isinstance(item, Mapping):
            scalar_match = any(
                _contains(k, topic) or (not isinstance(v, Mapping | list) and _contains(v, topic))
                for k, v in item.items()
            )
            if scalar_match:
                found.append(
                    json.dumps(dict(item), ensure_ascii=False, sort_keys=True, default=str)
                )
                return
            for child in item.values():
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(value)
    return found


class KnowledgeHandler:
    """Answer a knowledge or glossary question from local read-only files."""

    def __init__(
        self, state_dir: str | Path | None = None, glossary: str | Path | None = None
    ) -> None:
        if state_dir is None:
            state_dir = os.environ.get("DISCOVERY_STATE_DIR") or "/workspace/state/discovery"
        self.state_dir = Path(state_dir)
        self.glossary: Path | None = None
        if glossary is not None:
            self.glossary = Path(glossary)

    def __call__(self, topic: str, kind: str = "knowledge_question") -> str:
        topic = " ".join(str(topic).strip().split())[:64]
        if kind == "learning_question":
            return self._glossary_answer(topic)
        return self._knowledge_answer(topic)

    def _files(self) -> Iterable[Path]:
        study = self.state_dir / "market_study.json"
        if study.is_file():
            yield study
        reports = sorted(
            (p for p in self.state_dir.rglob("*.md") if "report" in p.name.casefold()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        yield from reports[:1]
        for name in (
            "yearboard.md",
            "lessons.json",
            "lessons.md",
            "memory.json",
            "discovery_memory.json",
        ):
            path = self.state_dir / name
            if path.is_file():
                yield path

    def _knowledge_answer(self, topic: str) -> str:
        if not topic or topic.casefold() == "recent":
            topic = "recent"
        sections: list[str] = []
        matched = False
        for path in self._files():
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            payload: Any | None = None
            if path.suffix == ".json":
                try:
                    payload = json.loads(text)
                except (TypeError, ValueError):
                    payload = None
            if topic.casefold() == "recent":
                snippet = " ".join(text.split())[:500]
            elif payload is not None:
                records = _matching_records(payload, topic)
                snippet = "\n".join(f"- {record}" for record in records)
            else:
                lines = [
                    line.strip()
                    for line in text.splitlines()
                    if topic.casefold() in line.casefold()
                ]
                snippet = "\n".join(f"- {line}" for line in lines[:8])
            if snippet:
                matched = True
                sections.append(f"Source: {path.name} ({_date(path, payload)})\n{snippet}")
        if not matched:
            return f"I have not tested {topic}."
        return f"What I found for {topic}:\n\n" + "\n\n".join(sections)

    def _glossary_answer(self, topic: str) -> str:
        key = topic.casefold().replace(" ", "_")
        if key in _CONCEPTS:
            return f"{topic}: {_CONCEPTS[key]}\nSource: fixed concept glossary."
        paths = [self.glossary] if self.glossary else []
        paths.extend((self.state_dir / "glossary.md", self.state_dir / "concepts.md"))
        for path in paths:
            if path is None or not path.is_file():
                continue
            try:
                lines = [
                    line.strip()
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if key in line.casefold()
                ]
            except OSError:
                continue
            if lines:
                return (
                    f"{topic}:\n- "
                    + "\n- ".join(lines[:6])
                    + f"\nSource: {path.name} ({_date(path)})."
                )
        return f"{topic} is not in the glossary."


def answer_knowledge(topic: str, kind: str = "knowledge_question") -> str:
    """Default process-local handler used by the chat router."""
    return KnowledgeHandler()(topic, kind)
