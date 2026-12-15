"""Research-only proposal builders and owner-decision recording.

This module is deliberately outside core and execution. It never imports a broker,
order manager, risk guardian, or gate implementation.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

MIN_SELECTION_TRADES = 30
MIN_HOLDOUT_TRADES = 20
EVIDENCE_HEADINGS = (
    "Definition and data window",
    "Event counts",
    "Reaction after cost versus control",
    "Per-year table",
    "Selection-versus-holdout results",
    "Cost sensitivity at 4 and 6 points",
    "Exit study result",
    "Drivers context",
    "Charts of example trades including losers",
    "What was not tested",
    "Verdict",
)


class ProposalRejected(ValueError):
    """Raised when a study row does not satisfy the proposal rules."""


def _number(row: Mapping[str, object], *keys: str) -> float | None:
    for key in keys:
        value = row.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, int | float):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                continue
    return None


def study_row_passes(row: Mapping[str, object]) -> bool:
    """Return whether a candidate is eligible for proposal creation."""
    required = (
        _number(row, "selection_trades", "train_trades"),
        _number(row, "holdout_trades", "test_trades"),
        _number(
            row,
            "selection_net_cost6",
            "selection_net_after_cost6",
            "selection_net_at_6",
        ),
        _number(
            row,
            "holdout_net_cost6",
            "holdout_net_after_cost6",
            "holdout_net_at_6",
        ),
        _number(row, "cost6_holdout_pf", "holdout_pf_cost6"),
    )
    if any(value is None for value in required):
        return False
    values = [float(value) for value in required if value is not None]
    if len(values) != 5:
        return False
    selection_trades, holdout_trades, selection_net_cost6, holdout_net_cost6, cost6_pf = values
    return bool(
        selection_trades >= MIN_SELECTION_TRADES
        and holdout_trades >= MIN_HOLDOUT_TRADES
        and selection_net_cost6 > 0
        and holdout_net_cost6 > 0
        and cost6_pf > 1.0
        and row.get("shuffled_control_beaten") is True
    )


def _value(row: Mapping[str, object], key: str) -> str:
    value = row.get(key)
    return "not available" if value is None or value == "" else str(value)


def build_proposal_file(row: Mapping[str, object], output_path: str | Path) -> Path:
    """Write a complete research proposal only when row passes the study rules."""
    if not study_row_passes(row):
        raise ProposalRejected("study row failed proposal rules")
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    instrument = _value(row, "instrument")
    event = _value(row, "event")
    text = "\n".join(
        [
            f"# {instrument} research proposal: {event}",
            "",
            "Status: research-only; not accepted, promoted, or executable.",
            "",
            "## Plain-language description",
            "",
            _value(row, "description"),
            "",
            "## Declarative specification",
            "",
            "instrument: " + instrument,
            "timeframe: " + _value(row, "timeframe"),
            "direction: " + _value(row, "direction"),
            "session: " + _value(row, "session"),
            "event: " + event,
            "entry: " + _value(row, "entry"),
            "exit: " + _value(row, "exit"),
            "",
            "## Human-only code sketch",
            "",
            "Human review only; no core or execution import.",
            "event = " + repr(event) + "; entry = research_only",
            "",
            "## Evidence pack",
            "",
            "### Definition and data window",
            "",
            _value(row, "data_window"),
            "",
            "### Event counts",
            "",
            f"Selection trades: {_value(row, 'selection_trades')}; "
            f"holdout trades: {_value(row, 'holdout_trades')}.",
            "",
            "### Reaction after cost versus control",
            "",
            _value(row, "reaction_vs_control"),
            "",
            "### Per-year table",
            "",
            _value(row, "per_year"),
            "",
            "### Selection-versus-holdout results",
            "",
            f"Selection: {_value(row, 'selection_result')}; "
            f"holdout: {_value(row, 'holdout_result')}.",
            "",
            "### Cost sensitivity at 4 and 6 points",
            "",
            _value(row, "cost_sensitivity"),
            "",
            "### Exit study result",
            "",
            _value(row, "exit_result"),
            "",
            "### Drivers context",
            "",
            _value(row, "drivers_context"),
            "",
            "### Charts of example trades including losers",
            "",
            _value(row, "charts"),
            "",
            "### What was not tested",
            "",
            _value(row, "not_tested"),
            "",
            "### Verdict",
            "",
            "Passes proposal study rules; remains research-only pending owner decision "
            "and the normal build/Gate 1/paper path.",
            "",
        ]
    )
    target.write_text(text, encoding="utf-8")
    return target


class ProposalDecisionRecorder:
    """Persist owner decisions and queue Accept for builder pickup."""

    def __init__(
        self,
        root: str | Path,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.root = Path(root)
        self.clock = clock
        self._lock = Lock()

    def __call__(self, proposal_id: str, decision: str, chat_id: str) -> str:
        if decision not in {"accept", "refuse", "ask_more"}:
            raise ValueError("unknown proposal decision")
        now = self.clock().astimezone(UTC)
        record = {
            "proposal_id": proposal_id,
            "decision": decision,
            "decided_at": now.isoformat(),
            "chat_id_hash": _hash_chat(chat_id),
        }
        path = self.root / "proposals" / "decisions.jsonl"
        with self._lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
            if decision == "accept":
                pending = dict(record)
                pending["status"] = "pending_builder_pickup"
                with (self.root / "proposals" / "pending_accepts.jsonl").open(
                    "a", encoding="utf-8"
                ) as handle:
                    handle.write(json.dumps(pending, sort_keys=True) + "\n")
        if decision == "accept":
            return (
                "Accepted for research review; the acceptance is recorded locally and "
                "waiting for builder pickup. "
                "No order was placed."
            )
        if decision == "refuse":
            return "Refused and recorded; no trading action was taken."
        return "More evidence requested; no trading action was taken."

    def pending_accepts(self) -> list[dict[str, object]]:
        """Return locally queued accepts for the read-only VM pickup check."""
        path = self.root / "proposals" / "pending_accepts.jsonl"
        if not path.exists():
            return []
        rows: list[dict[str, object]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows


def _hash_chat(chat_id: str) -> str:
    return hashlib.sha256(chat_id.encode("utf-8")).hexdigest()[:16]
