from __future__ import annotations

import ast
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from test_telegram_channel import FakeTransport, make_channel

from trader.research.proposals import (
    EVIDENCE_HEADINGS,
    ProposalDecisionRecorder,
    ProposalRejected,
    build_proposal_file,
)


def test_proposal_buttons_record_decision_without_execution() -> None:
    transport = FakeTransport()
    calls: list[tuple[str, str, str]] = []

    def record(proposal_id: str, decision: str, chat_id: str) -> str:
        calls.append((proposal_id, decision, chat_id))
        return "Recorded for research only."

    channel, _ = make_channel(transport, proposal_decision_handler=record)
    proposal_id = "nsxusd_3m_reject_up_vwap_eq_trend2"
    channel.send_proposal(proposal_id, "Research proposal")
    markup = transport.messages[-1][2]
    buttons = markup["inline_keyboard"][0]
    assert [button["text"] for button in buttons] == ["Accept", "Refuse", "Ask more"]
    assert all(len(button["callback_data"].encode("utf-8")) <= 64 for button in buttons)
    callback = buttons[1]["callback_data"]
    channel.handle_update(
        {
            "callback_query": {
                "id": "callback-1",
                "data": callback,
                "message": {"chat": {"id": "owner"}},
            }
        }
    )
    assert calls == [(proposal_id, "refuse", "owner")]
    assert "research" in transport.messages[-1][1].lower()


def test_proposal_nonce_is_single_use() -> None:
    transport = FakeTransport()
    calls: list[str] = []
    channel, _ = make_channel(
        transport,
        proposal_decision_handler=lambda proposal_id, decision, chat_id: (
            calls.append(decision) or "ok"
        ),
    )
    channel.send_proposal("candidate-2", "Research proposal")
    callback = transport.messages[-1][2]["inline_keyboard"][0][0]["callback_data"]
    update = {
        "callback_query": {
            "id": "callback-1",
            "data": callback,
            "message": {"chat": {"id": "owner"}},
        }
    }
    channel.handle_update(update)
    channel.handle_update(update)
    assert calls == ["accept"]
    assert "expired" in transport.messages[-1][1].lower() or "invalid" in (
        transport.callbacks[-1][1].lower()
    )


def test_core_does_not_import_proposals() -> None:
    root = Path(__file__).parents[2] / "src" / "trader"
    protected = (root / "core", root / "execution")
    for folder in protected:
        for path in folder.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                assert all("proposals" not in name for name in names), path


def test_proposal_evidence_pack_contains_required_sections() -> None:
    path = Path(__file__).parents[2] / "proposals" / "nsxusd_3m_reject_up_vwap_eq_trend2.md"
    text = path.read_text(encoding="utf-8")
    headings = (
        "Plain-language description",
        "Declarative specification",
        "Evidence pack",
        *EVIDENCE_HEADINGS,
    )
    for heading in headings:
        assert heading in text


def _planted_row() -> dict[str, object]:
    return {
        "instrument": "TEST",
        "event": "planted_edge",
        "timeframe": "3m",
        "direction": "long",
        "session": "New York",
        "entry": "event close",
        "exit": "time_12",
        "description": "A planted research edge.",
        "data_window": "2020-2025",
        "selection_trades": 40,
        "holdout_trades": 25,
        "selection_net": 100.0,
        "holdout_net": 50.0,
        "selection_net_cost6": 80.0,
        "holdout_net_cost6": 30.0,
        "cost6_holdout_pf": 1.2,
        "shuffled_control_beaten": True,
    }


def test_builder_rejects_failing_row_without_writing(tmp_path) -> None:
    target = tmp_path / "proposals" / "failed.md"
    row = _planted_row()
    row["holdout_net_cost6"] = -1.0
    with pytest.raises(ProposalRejected):
        build_proposal_file(row, target)
    assert not target.exists()


def test_builder_rejects_selection_that_fails_at_six_point_cost(tmp_path) -> None:
    row = _planted_row()
    row["selection_net"] = 100.0
    row["selection_net_cost6"] = -1.0
    with pytest.raises(ProposalRejected):
        build_proposal_file(row, tmp_path / "proposal.md")


def test_builder_rejects_holdout_pf_at_exactly_one(tmp_path) -> None:
    row = _planted_row()
    row["cost6_holdout_pf"] = 1.0
    with pytest.raises(ProposalRejected):
        build_proposal_file(row, tmp_path / "proposal.md")


def test_builder_contains_every_evidence_item_and_marks_missing_data(tmp_path) -> None:
    target = build_proposal_file(_planted_row(), tmp_path / "proposal.md")
    text = target.read_text(encoding="utf-8")
    assert all(heading in text for heading in EVIDENCE_HEADINGS)
    assert "not available" in text


def test_accept_records_decision_and_pending_builder_pickup(tmp_path) -> None:
    recorder = ProposalDecisionRecorder(
        tmp_path, clock=lambda: datetime(2026, 12, 15, 19, 0, tzinfo=UTC)
    )
    message = recorder("planted_edge", "accept", "owner")
    decision = json.loads((tmp_path / "proposals" / "decisions.jsonl").read_text())
    pending = json.loads((tmp_path / "proposals" / "pending_accepts.jsonl").read_text())
    assert decision["proposal_id"] == "planted_edge"
    assert decision["decision"] == "accept"
    assert "No order" in message
    assert "waiting for builder pickup" in message
    assert pending["proposal_id"] == "planted_edge"
    assert pending["status"] == "pending_builder_pickup"
    assert recorder.pending_accepts() == [pending]
