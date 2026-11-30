"""The cycle report the owner reads: what was learned, what passed, what came closest."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from trader.discovery.models import Candidate, Outcome, ResearchDocument


class RankedCandidate(BaseModel):
    name: str
    origin: str
    instrument: str
    timeframe_minutes: int
    verdict: str
    reason: str
    oos_pf: float | None = None
    holdout_pf: float | None = None
    trades: int | None = None
    max_dd: float | None = None
    rationale: str = ""
    sources: list[str] = Field(default_factory=list)
    spec_hash: str = ""


class DiscoveryReport(BaseModel):
    cycle_id: str
    started_at: datetime
    finished_at: datetime
    queries: list[str]
    documents: list[dict[str, str]]
    hypotheses_proposed: int
    specs_rejected_as_invalid: int
    candidates_tested: int
    passed_gate1: list[RankedCandidate]
    closest: list[RankedCandidate]
    rejection_reasons: dict[str, int]
    lessons: list[str]
    llm_available: bool
    notes: list[str] = Field(default_factory=list)

    def headline(self) -> str:
        if self.passed_gate1:
            best = self.passed_gate1[0]
            return (
                f"Discovery: {len(self.passed_gate1)} strategy(ies) passed Gate 1 out of "
                f"{self.candidates_tested} tested. Best: {best.name} on {best.instrument} "
                f"{best.timeframe_minutes}m (OOS PF {_n(best.oos_pf)}, trades {best.trades})."
            )
        line = (
            f"Discovery: read {len(self.documents)} sources, tested {self.candidates_tested} "
            "strategies, none passed Gate 1."
        )
        if self.closest:
            near = self.closest[0]
            line += (
                f" Closest: {near.name} on {near.instrument} {near.timeframe_minutes}m "
                f"(OOS PF {_n(near.oos_pf)}, trades {near.trades}; {near.reason or near.verdict})."
            )
        return line

    def markdown(self) -> str:
        out = [f"# Strategy discovery cycle {self.cycle_id}", "", self.headline(), ""]
        if not self.llm_available:
            out += [
                "> The language model was unavailable (budget or provider); only deterministic "
                "modifications of earlier near-misses were tried.",
                "",
            ]
        out += ["## Passed Gate 1", ""]
        out += _table(self.passed_gate1) if self.passed_gate1 else ["None this cycle.", ""]
        out += ["## Closest misses", ""]
        out += _table(self.closest) if self.closest else ["Nothing tested.", ""]
        if self.rejection_reasons:
            out += ["## Why strategies were rejected", ""]
            out += [
                f"- {reason}: {count}"
                for reason, count in sorted(
                    self.rejection_reasons.items(), key=lambda item: -item[1]
                )
            ]
            out.append("")
        if self.lessons:
            out += ["## What the agent learned", ""] + [f"- {item}" for item in self.lessons] + [""]
        if self.documents:
            out += ["## Sources read", ""]
            out += [f"- [{doc['title']}]({doc['url']}) ({doc['source']})" for doc in self.documents]
            out.append("")
        if self.notes:
            out += ["## Notes", ""] + [f"- {item}" for item in self.notes] + [""]
        out += [
            "_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here "
            "places an order or changes a limit._",
        ]
        return "\n".join(out)

    def write(self, directory: str | Path) -> Path:
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        stamp = self.finished_at.strftime("%Y%m%dT%H%M%SZ")
        markdown = root / f"{stamp}.md"
        markdown.write_text(self.markdown(), encoding="utf-8")
        (root / "latest.md").write_text(self.markdown(), encoding="utf-8")
        (root / "latest.json").write_text(
            json.dumps(json.loads(self.model_dump_json()), indent=1), encoding="utf-8"
        )
        return markdown


def rank(
    candidates: dict[str, Candidate], outcomes: dict[str, Outcome], *, count: int = 8
) -> tuple[list[RankedCandidate], list[RankedCandidate]]:
    rows: list[RankedCandidate] = []
    for key, outcome in outcomes.items():
        candidate = candidates.get(key)
        if candidate is None or outcome.verdict in {"error", "skipped", "not_tested"}:
            continue
        metrics = outcome.metrics
        rows.append(
            RankedCandidate(
                name=candidate.name,
                origin=candidate.origin,
                instrument=candidate.instrument,
                timeframe_minutes=candidate.timeframe_minutes,
                verdict=outcome.verdict,
                reason=outcome.reason,
                oos_pf=_float(metrics.get("oos_pf")),
                holdout_pf=_float(metrics.get("holdout_pf")),
                trades=_int(metrics.get("trades")),
                max_dd=_float(metrics.get("max_dd")),
                rationale=candidate.rationale,
                sources=list(candidate.source_urls),
                spec_hash=key,
            )
        )
    passed = [row for row in rows if row.verdict == "passed_gate1"]
    passed.sort(key=lambda row: (row.holdout_pf or 0.0, row.oos_pf or 0.0), reverse=True)
    misses = [row for row in rows if row.verdict != "passed_gate1" and (row.trades or 0) > 0]
    misses.sort(key=lambda row: row.oos_pf or 0.0, reverse=True)
    return passed[:count], misses[:count]


def _table(rows: list[RankedCandidate]) -> list[str]:
    lines = [
        "| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} | {row.instrument} | {row.timeframe_minutes}m | {_n(row.oos_pf)} | "
            f"{_n(row.holdout_pf)} | {row.trades if row.trades is not None else '-'} | "
            f"{_n(row.max_dd)} | {row.reason or row.verdict} |"
        )
    return [*lines, ""]


def _n(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def docs_for_report(documents: list[ResearchDocument]) -> list[dict[str, str]]:
    return [{"title": doc.title, "url": doc.url, "source": doc.source} for doc in documents]
