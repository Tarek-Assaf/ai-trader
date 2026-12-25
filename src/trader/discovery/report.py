"""The cycle report the owner reads: what was learned, what passed, what came closest."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from trader.discovery.models import Candidate, Outcome, ResearchDocument, StudyRecord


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
    studies: list[StudyRecord] = Field(default_factory=list)
    wishlist: list[str] = Field(default_factory=list)
    planner_card: dict[str, Any] = Field(default_factory=dict)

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
        if self.studies:
            out += ["## Studies and how to trade them (paper only)", ""]
            for study in self.studies:
                out += _study_lines(study)
        if self.wishlist:
            out += (
                ["## What the agent asked for", ""] + [f"- {item}" for item in self.wishlist] + [""]
            )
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
        if self.planner_card:
            card = self.planner_card
            planner_study = card.get("study") or {}
            out += ["## Planner card", ""]
            out.append(f"- Planned at: {card.get('planned_at', 'unknown')}")
            out.append(f"- Provider: {card.get('provider', 'unknown')}")
            if card.get("fallback_reason"):
                out.append(f"- Fallback: {card['fallback_reason']}")
            queries = card.get("selected_queries") or []
            if queries:
                out.append("- Next studies:")
                out.extend(f"  - {query}" for query in queries)
            out.append(f"- Study date: {planner_study.get('date', 'unknown')}")
            if planner_study.get("window") is not None:
                out.append(f"- Study window: {json.dumps(planner_study['window'], sort_keys=True)}")
            else:
                out.append(
                    "- Study window: unavailable ("
                    f"{planner_study.get('window_note', 'not retained')})"
                )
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
        planner = json.dumps(self.planner_card, indent=1, ensure_ascii=False)
        (root / f"{stamp}.planner.json").write_text(planner, encoding="utf-8")
        (root / "planner.json").write_text(planner, encoding="utf-8")
        planner_markdown = self._planner_markdown()
        (root / f"{stamp}.planner.md").write_text(planner_markdown, encoding="utf-8")
        (root / "planner.md").write_text(planner_markdown, encoding="utf-8")
        return markdown

    def _planner_markdown(self) -> str:
        """Render the retained planner card without adding model-generated claims."""
        if not self.planner_card:
            return "# Planner card\n\nNo planner card was retained for this cycle.\n"
        card = self.planner_card
        planner_study = card.get("study") or {}
        lines = [
            f"# Planner card {card.get('cycle_id', self.cycle_id)}",
            "",
            f"- Planned at: {card.get('planned_at', 'unknown')}",
            f"- Provider: {card.get('provider', 'unknown')}",
        ]
        if card.get("fallback_reason"):
            lines.append(f"- Fallback reason: {card['fallback_reason']}")
        lines += ["", "## Selected studies", ""]
        for item in card.get("next_planned_studies") or []:
            url = item.get("url")
            lines.append(f"- {item.get('query', '')}" + (f" ({url})" if url else ""))
        if not card.get("next_planned_studies"):
            lines.append("None retained.")
        lines += ["", "## Study window", "", f"- Date: {planner_study.get('date', 'unknown')}"]
        if planner_study.get("window") is not None:
            lines.append(f"- Window: {json.dumps(planner_study['window'], sort_keys=True)}")
        else:
            lines.append(
                f"- Window: unavailable ({planner_study.get('window_note', 'not retained')})"
            )
        lines.append("")
        return "\n".join(lines)


def _study_lines(study: StudyRecord) -> list[str]:
    plan = study.plan
    lines = [
        f"### {study.name} ({study.instrument} {study.timeframe_minutes}m, {study.verdict})",
        "",
        plan.summary or "No plan written.",
        f"Confidence: {plan.confidence}; paper-ready: {'yes' if plan.paper_ready else 'no'}.",
        "",
    ]
    if plan.trade_when:
        lines += ["Trade when:"] + [f"- {item}" for item in plan.trade_when] + [""]
    if plan.stay_out_when:
        lines += ["Stay out when:"] + [f"- {item}" for item in plan.stay_out_when] + [""]
    if plan.risk_notes:
        lines += ["Risks:"] + [f"- {item}" for item in plan.risk_notes] + [""]
    if study.measured:
        lines += [f"Measured: {', '.join(sorted(study.measured))}.", ""]
    if study.variants:
        lines += ["Modified and merged versions tested:", ""]
        lines += _variant_table(study)
    for item in study.portfolios:
        combined = item.get("combined", {})
        lines.append(
            f"- Together with {item.get('with')}: PF {combined.get('pf')}, "
            f"{combined.get('trades')} trades, daily correlation "
            f"{item.get('daily_pnl_correlation')}."
        )
    return [*lines, ""] if study.portfolios else lines


def _variant_table(study: StudyRecord) -> list[str]:
    lines = [
        "| Version | How | OOS PF | Holdout PF | Trades | Verdict |",
        "|---|---|---|---|---|---|",
    ]
    for item in study.variants:
        lines.append(
            f"| {item.name} | {item.origin} | {_n(item.oos_pf)} | {_n(item.holdout_pf)} | "
            f"{item.trades if item.trades is not None else '-'} | {item.reason or item.verdict} |"
        )
    return [*lines, ""]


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
