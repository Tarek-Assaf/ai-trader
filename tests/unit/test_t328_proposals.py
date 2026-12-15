from __future__ import annotations

import ast
from pathlib import Path

from trader.channels.telegram import TelegramChannel

from test_telegram_channel import FakeTransport, make_channel


def test_proposal_buttons_record_decision_without_execution() -> None:
    transport = FakeTransport()
    calls: list[tuple[str, str, str]] = []

    def record(proposal_id: str, decision: str, chat_id: str) -> str:
        calls.append((proposal_id, decision, chat_id))
        return "Recorded for research only."

    channel, _ = make_channel(transport, proposal_decision_handler=record)
    channel.send_proposal("candidate-1", "Research proposal")
    markup = transport.messages[-1][2]
    buttons = markup["inline_keyboard"][0]
    assert [button["text"] for button in buttons] == ["Accept", "Refuse", "Ask more"]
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
    assert calls == [("candidate-1", "refuse", "owner")]
    assert "research" in transport.messages[-1][1].lower()


def test_proposal_nonce_is_single_use() -> None:
    transport = FakeTransport()
    calls: list[str] = []
    channel, _ = make_channel(
        transport,
        proposal_decision_handler=lambda proposal_id, decision, chat_id: calls.append(decision)
        or "ok",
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
    for path in root.rglob("*.py"):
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
    for heading in (
        "Plain-language description",
        "Declarative specification",
        "Evidence pack",
        "Event counts",
        "Reaction after cost versus control",
        "Selection-year table",
        "Holdout table",
        "Exit study result",
        "Drivers context",
        "Charts and example trades",
        "What was not tested",
        "Verdict",
    ):
        assert heading in text
