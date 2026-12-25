"""Deterministic, read-only answers about what discovery tested and what terms mean.

Every figure in a reply is read from a file the discovery worker wrote.  The language
model only picks the topic; it never supplies numbers.  Nothing here reaches a broker,
an order or a setting.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from trader.discovery.market_study import Reaction
from trader.discovery.mission import state_dir as discovery_state_dir

MAX_REPLY_CHARS = 3400  # Telegram allows 4096; leave room for the channel's own text
_MAX_ITEMS = 4
_VWAP_NOTE = "HistData has no volume: this is an equal-weight average, not true VWAP."
_NOT_TESTED = "I have not tested that"
_GLOSSARY = Path(__file__).with_name("knowledge_glossary.json")
_EVIDENCE = Path(__file__).resolve().parents[3] / "docs" / "evidence"

_WORD_RE = re.compile(r"[a-z0-9]+")
_NAME_PERIOD_RE = re.compile(r"(ema|sma|rsi|adx|atr)(\d+)")
_URL_RE = re.compile(r"\(?\bhttps?://\S+")
_ISO_DATE_RE = re.compile(r"\b(20\d{2})-?(\d{2})-?(\d{2})(?=\b|T)")
_FILLER = frozenset(
    "a an the of on in for with about did you test tested learn learned what strategy "
    "strategies indicator indicators pattern patterns event events".split()
)
_SYNONYMS = {
    "crosses": "cross",
    "crossing": "cross",
    "crossover": "cross",
    "rejection": "reject",
    "rejects": "reject",
    "rejected": "reject",
}
_INSTRUMENTS = {
    "nas100": "NSXUSD",
    "us100": "NSXUSD",
    "nasdaq": "NSXUSD",
    "nsxusd": "NSXUSD",
    "gold": "XAUUSD",
    "xau": "XAUUSD",
    "xauusd": "XAUUSD",
}
_RECENT = frozenset({"", "recent", "latest", "anything", "everything", "all", "recently"})
_VERDICT_ORDER = ("survives", "tentative", "noise", "not_measured")
_DIRECTIONS = {1: "bullish", -1: "bearish", 0: "either way"}


def _words(text: str) -> set[str]:
    """Whole name parts, so 9 never matches 19; ``ema9`` and ``ema_9`` read the same."""
    found: set[str] = set()
    for word in _WORD_RE.findall(text.casefold()):
        match = _NAME_PERIOD_RE.fullmatch(word)
        parts = match.groups() if match else (word,)
        found.update(_SYNONYMS.get(part, part) for part in parts)
    if "avwap" in found:
        found.add("vwap")
    return found


@dataclass(frozen=True)
class _Item:
    """One thing the owner asked about."""

    label: str
    words: frozenset[str]
    instrument: str | None = None

    def in_text(self, text: str) -> bool:
        words = _words(text)
        if self.instrument is not None and not self.words:
            return any(_INSTRUMENTS.get(word) == self.instrument for word in words)
        return self.words <= words

    def in_row(self, row: Reaction) -> bool:
        if self.instrument is not None and row.instrument != self.instrument:
            return False
        # "avwap" asks for the anchored line only; "vwap" asks for both.
        return self.words <= _words(row.concept)


def _items(topic: str) -> list[_Item]:
    items: list[_Item] = []
    for part in re.split(r"\s+(?:and|or|vs\.?)\s+|[,/&+?]", topic, flags=re.IGNORECASE):
        words = _WORD_RE.findall(part.casefold())
        instrument = next((_INSTRUMENTS[w] for w in words if w in _INSTRUMENTS), None)
        rest = " ".join(w for w in words if w not in _INSTRUMENTS and w not in _FILLER)
        meaning = frozenset(_words(rest) - ({"vwap"} if "avwap" in _words(rest) else set()))
        if meaning or instrument:
            items.append(_Item(" ".join(part.split()), meaning, instrument))
    return items[:_MAX_ITEMS]


@dataclass(frozen=True)
class _Source:
    name: str
    date: str
    text: str
    payload: Any = None


def _read(path: Path) -> _Source | None:
    """The file's text and date, or None when it is absent or unreadable."""
    try:
        text = path.read_text(encoding="utf-8")
        modified = datetime.fromtimestamp(path.stat().st_mtime, UTC)
        payload = json.loads(text) if path.suffix == ".json" else None
    except (OSError, ValueError):
        return None
    stamp = None
    if isinstance(payload, Mapping):
        stamp_value = (
            payload.get("computed_at") or payload.get("generated_at") or payload.get("date")
        )
        stamp = _ISO_DATE_RE.search(str(stamp_value or ""))
    elif path.suffix == ".md":
        stamp = _ISO_DATE_RE.search("\n".join(text.splitlines()[:5]))
    date = "-".join(stamp.groups()) if stamp else f"file updated {modified:%Y-%m-%d}"
    return _Source(path.name, date, text, payload)


def _study_rows(source: _Source | None) -> list[Reaction]:
    if source is None or not isinstance(source.payload, Mapping):
        return []
    rows: list[Reaction] = []
    table = source.payload.get("table")
    for raw in table if isinstance(table, list) else []:
        try:
            rows.append(Reaction(**raw))
        except TypeError:
            continue
    return rows


def _verdict(row: Reaction) -> str:
    if row.verdict is not None:
        return row.verdict
    try:
        return "survives" if row.survives else "noise"
    except TypeError:
        return "noise"


def _rank(row: Reaction) -> tuple[int, int, str, str, int]:
    verdict = _verdict(row)
    order = _VERDICT_ORDER.index(verdict) if verdict in _VERDICT_ORDER else len(_VERDICT_ORDER)
    return order, -row.events, row.concept, row.session, row.horizon_bars


def _counts(rows: Sequence[Reaction]) -> str:
    totals: dict[str, int] = {}
    for row in rows:
        verdict = _verdict(row)
        totals[verdict] = totals.get(verdict, 0) + 1
    order = {name: index for index, name in enumerate(_VERDICT_ORDER)}
    return ", ".join(
        f"{totals[name]} {name.replace('_', ' ')}"
        for name in sorted(totals, key=lambda name: order.get(name, len(order)))
    )


def _row_line(row: Reaction, cited: Sequence[str]) -> str:
    mean = row.mean_atr
    if isinstance(mean, int | float) and math.isfinite(mean):
        result = f"{mean:+.3f} ATR after cost"
    else:
        result = "too few events to measure"
    citing = "cited by " + ", ".join(cited) if cited else "none cite it"
    return (
        f"- {row.concept}, {_DIRECTIONS.get(row.direction, row.direction)}, {row.session}, "
        f"{row.horizon_bars} bars: {row.events} events, {result}, "
        f"{_verdict(row).replace('_', ' ')}, {row.years_positive} of {row.years_measured} "
        f"years positive; {citing}"
    )


def _strategies(memory: _Source | None, report: _Source | None) -> list[tuple[str, str]]:
    """(name, searchable text) of tested strategies, used to say which ones cite an event."""
    found: list[tuple[str, str]] = []
    if memory is not None and isinstance(memory.payload, Mapping):
        tested = memory.payload.get("tested")
        for entry in tested.values() if isinstance(tested, Mapping) else []:
            if isinstance(entry, Mapping) and entry.get("name"):
                text = f"{entry['name']} {json.dumps(entry.get('spec', {}))}"
                found.append((str(entry["name"]), text))
    if report is not None and isinstance(report.payload, Mapping):
        for key in ("passed_gate1", "closest"):
            entries = report.payload.get(key)
            for entry in entries if isinstance(entries, list) else []:
                if isinstance(entry, Mapping) and entry.get("name"):
                    text = f"{entry['name']} {entry.get('rationale', '')}"
                    found.append((str(entry["name"]), text))
    return found


def _cited_by(concept: str, strategies: Sequence[tuple[str, str]]) -> list[str]:
    exact = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(concept)}(?![A-Za-z0-9_])")
    names = dict.fromkeys(name[:60] for name, text in strategies if exact.search(text))
    return list(names)[:2]


def _lesson_strings(source: _Source) -> Iterable[str]:
    payload = source.payload
    if payload is None:
        yield from (line.strip(" -#*") for line in source.text.splitlines())
        return
    values = payload.get("lessons", []) if isinstance(payload, Mapping) else payload
    for value in values if isinstance(values, list) else []:
        if isinstance(value, str):
            yield value


def _clip(text: str, limit: int = 180) -> str:
    clean = " ".join(_URL_RE.sub("", text).split())
    return clean if len(clean) <= limit else clean[: limit - 3].rstrip() + "..."


class KnowledgeHandler:
    """Answer a question from local read-only files; no broker access."""

    def __init__(
        self,
        state_dir: str | Path | None = None,
        glossary: str | Path | None = None,
        evidence_dir: str | Path | None = None,
    ) -> None:
        self.state_dir = Path(state_dir) if state_dir is not None else discovery_state_dir()
        self.glossary = Path(glossary) if glossary is not None else _GLOSSARY
        if evidence_dir is not None:
            self.evidence_dir = Path(evidence_dir)
        elif state_dir is None:
            self.evidence_dir = _EVIDENCE
        else:
            # Isolated callers/tests must opt in to repository evidence. This
            # keeps a missing custom state directory genuinely missing.
            self.evidence_dir = self.state_dir / "evidence"

    def __call__(self, topic: str, kind: str = "knowledge_question") -> str:
        clean = " ".join(str(topic).split())[:64]
        if kind == "learning_question":
            return self._glossary_answer(clean)
        return self._knowledge_answer(clean)[:MAX_REPLY_CHARS]

    # -- files -------------------------------------------------------------------------------
    def _load(self) -> tuple[dict[str, _Source], list[str]]:
        """Readable files by role, and the names of files that exist but cannot be read."""
        paths = {
            "study": self.state_dir / "market_study.json",
            "report": self.state_dir / "reports" / "latest.md",
            "report_data": self.state_dir / "reports" / "latest.json",
            "yearboard": self.state_dir / "yearboard.md",
            "memory": self.state_dir / "memory.json",
            "lessons_json": self.state_dir / "lessons.json",
            "lessons_md": self.state_dir / "lessons.md",
            # These are allow-listed, read-only evidence artifacts.  They are
            # deliberately separate from discovery state so answers can say
            # when a trade-path field was not retained instead of inferring it.
            "t331_loss_autopsy": self.evidence_dir / "t331_loss_autopsy.md",
            "t342_trade_paths": self.evidence_dir / "t342_trade_paths.json",
            "t350_weekly_lessons": self.evidence_dir / "t350" / "t350_weekly_lessons.json",
        }
        sources: dict[str, _Source] = {}
        broken: list[str] = []
        for role, path in paths.items():
            source = _read(path)
            if source is not None:
                sources[role] = source
            elif path.exists():
                broken.append(path.name)
        return sources, broken

    # -- what was tested ---------------------------------------------------------------------
    def _knowledge_answer(self, topic: str) -> str:
        sources, broken = self._load()
        if not any(role != "report_data" for role in sources):
            return "The discovery files are missing or unreadable, so I cannot say what was tested."
        items = [] if topic.casefold().strip(" ?.!") in _RECENT else _items(topic)
        if not items:
            return self._recent_answer(sources, broken)
        return self._topic_answer(items, sources, broken)

    def _topic_answer(
        self, items: Sequence[_Item], sources: Mapping[str, _Source], broken: Sequence[str]
    ) -> str:
        study = sources.get("study")
        rows = _study_rows(study)
        searched = [s for role, s in sources.items() if role != "report_data"]
        head = ["What I found for " + " and ".join(item.label for item in items) + ":"]
        if any(item.words & {"vwap", "avwap"} for item in items):
            head.append(_VWAP_NOTE)
        if broken:
            head.append("Could not read: " + ", ".join(broken) + ".")

        # One block per asked item and market, so none of them crowds out the others.
        blocks: list[tuple[str, list[Reaction]]] = []
        absent: list[str] = []
        mentions: list[str] = []
        for item in items:
            matched = sorted((row for row in rows if item.in_row(row)), key=_rank)
            for instrument in sorted({row.instrument for row in matched}):
                group = [row for row in matched if row.instrument == instrument]
                title = f"{item.label}, {instrument}: {_counts(group)}"
                blocks.append((title, group))
            found = self._mentions(item, sources)
            mentions.extend(line for line in found if line not in mentions)
            if not matched and not found:
                names = ", ".join(f"{s.name} ({s.date})" for s in searched)
                absent.append(f"{_NOT_TESTED}: {item.label}. Searched: {names}.")
            elif not matched:
                head.append(f"No study rows for {item.label}; it is only mentioned below.")

        tail = list(absent)
        if mentions:
            tail.append("Also in the files:\n" + "\n".join(mentions[:8]))
        if not blocks:
            return "\n\n".join(["\n".join(head), *tail])

        assert study is not None
        head.append(
            f"Source: {study.name} ({study.date}), 5-minute bars; best verdicts first, "
            "then most events."
        )
        strategies = _strategies(sources.get("memory"), sources.get("report_data"))
        shown: list[list[str]] = [[] for _ in blocks]
        total = sum(len(group) for _, group in blocks)
        fixed = "\n\n".join(["\n".join(head), *(title for title, _ in blocks), *tail])
        room = MAX_REPLY_CHARS - len(fixed) - 120  # 120 for the omitted-rows line
        count = 0
        # Take rows in turns so every block gets some before any block gets more.
        for turn in range(max(len(group) for _, group in blocks)):
            for index, (_, group) in enumerate(blocks):
                if turn >= len(group):
                    continue
                row = group[turn]
                line = _row_line(row, _cited_by(row.concept, strategies))
                if len(line) + 1 > room:
                    continue
                shown[index].append(line)
                room -= len(line) + 1
                count += 1
        body = ["\n".join([title, *lines]) for (title, _), lines in zip(blocks, shown, strict=True)]
        if total > count:
            tail.append(f"Study rows left out: {total - count}.")
        return "\n\n".join(["\n".join(head), *body, *tail])

    def _mentions(self, item: _Item, sources: Mapping[str, _Source]) -> list[str]:
        """Matching lines from the report, year board and lessons, each with source and date."""
        found: list[str] = []
        for role in ("report", "yearboard", "t331_loss_autopsy", "t342_trade_paths"):
            source = sources.get(role)
            if source is None:
                continue
            lines = [line for line in source.text.splitlines() if item.in_text(line)]
            if not lines and item.in_text(source.name.replace("_", " ").rsplit(".", 1)[0]):
                lines = [
                    "Read-only evidence file is present; its retained fields and "
                    "limitations are not inferred; no causality is claimed."
                ]
            found.extend(f"- {source.name} ({source.date}): {_clip(line)}" for line in lines[:2])
        for role in ("memory", "lessons_json", "lessons_md", "t350_weekly_lessons"):
            source = sources.get(role)
            if source is None:
                continue
            lessons = [
                text
                for text in _lesson_strings(source)
                if item.in_text(text) and "holdout" not in text.casefold()
            ]
            if lessons:
                found.extend(
                    f"- lesson, {source.name} ({source.date}): {_clip(text)}"
                    for text in lessons[-3:]
                )
            elif item.in_text(source.name.replace("_", " ").rsplit(".", 1)[0]):
                found.append(
                    f"- {source.name} ({source.date}): read-only evidence is present; "
                    "missing retained fields remain explicitly missing."
                )
        return found

    def _recent_answer(self, sources: Mapping[str, _Source], broken: Sequence[str]) -> str:
        parts = ["The latest I have:"]
        if broken:
            parts.append("Could not read: " + ", ".join(broken) + ".")
        report = sources.get("report")
        if report is not None:
            lines = [
                line.strip(" #>")
                for line in report.text.splitlines()
                if line.strip() and not line.startswith("#")
            ]
            if lines:
                parts.append(f"Latest report ({report.date}): {_clip(lines[0], 500)}")
        lessons: list[str] = []
        for role in ("memory", "lessons_json", "lessons_md"):
            source = sources.get(role)
            if source is None:
                continue
            visible = [
                text
                for text in _lesson_strings(source)
                if text.strip() and "holdout" not in text.casefold()
            ]
            lessons.extend(f"- {_clip(text)} ({source.date})" for text in visible[-3:])
        for role in ("t331_loss_autopsy", "t342_trade_paths", "t350_weekly_lessons"):
            source = sources.get(role)
            if source is not None:
                parts.append(
                    f"Read-only evidence ({source.name}, {source.date}) is available; "
                    "answers preserve its missing-field and no-causality limitations."
                )
        if lessons:
            parts.append("Newest lessons:\n" + "\n".join(lessons[:6]))
        study = sources.get("study")
        rows = _study_rows(study)
        if study is not None and rows:
            lines = [
                f"- {instrument}: {_counts([r for r in rows if r.instrument == instrument])}"
                for instrument in sorted({row.instrument for row in rows})
            ]
            parts.append(f"Market study verdicts ({study.date}):\n" + "\n".join(lines))
        board = sources.get("yearboard")
        if board is not None:
            parts.append(f"A year board is also on file ({board.date}).")
        if len(parts) == 1:
            parts.append("The files hold no report, lessons or study results yet.")
        return "\n\n".join(parts)

    # -- what a term means -------------------------------------------------------------------
    def _glossary_answer(self, topic: str) -> str:
        try:
            data = json.loads(self.glossary.read_text(encoding="utf-8"))
            definitions = {str(key): str(value) for key, value in data.items()}
        except (OSError, ValueError, AttributeError):
            return "The glossary file is missing or unreadable right now."
        query = _words(topic) - _FILLER
        for candidate, definition in definitions.items():
            words = _words(candidate)
            # "EMA 9" is still a question about what an EMA is.
            if words and words == {word for word in query if not word.isdigit()}:
                return f"{topic}: {definition}\nSource: fixed glossary ({self.glossary.name})."
        return f"{topic} is not in the glossary."


def answer_knowledge(topic: str, kind: str = "knowledge_question") -> str:
    return KnowledgeHandler()(topic, kind)
