from __future__ import annotations

import asyncio
import json

from trader.channels.knowledge import KnowledgeHandler
from trader.channels.router import ChatRouter, RoutedIntent


def run(coro):
    return asyncio.run(coro)


def test_knowledge_answer_uses_files_and_says_when_absent(tmp_path) -> None:
    (tmp_path / "market_study.json").write_text(
        json.dumps(
            {
                "generated_at": "2026-12-14T01:00:00Z",
                "events": [{"name": "ema_vwap_eq_cross_up_9", "verdict": "noise", "events": 42}],
            }
        ),
        encoding="utf-8",
    )
    handler = KnowledgeHandler(tmp_path)
    answer = handler("EMA 9")
    assert "market_study.json" in answer
    assert "noise" in answer
    assert "42" in answer
    assert "files missing or unreadable" in handler("RSI 99")


def test_learning_answer_uses_fixed_glossary(tmp_path) -> None:
    answer = KnowledgeHandler(tmp_path)("fair value gap", "learning_question")
    assert "three-candle" in answer
    assert "fixed concept glossary" in answer
    assert "not in the glossary" in KnowledgeHandler(tmp_path)(
        "made up concept", "learning_question"
    )


def test_owner_example_splits_topics_and_reads_latest_report(tmp_path) -> None:
    (tmp_path / "market_study.json").write_text(
        json.dumps(
            {
                "computed_at": "2026-12-14T01:00:00Z",
                "table": [
                    {
                        "event": "ema_vwap_eq_cross_up_9",
                        "instrument": "NSXUSD",
                        "timeframe": "3m",
                        "events": 41,
                        "verdict": "noise",
                        "years_positive": 2,
                    },
                    {"event": "ema_cross_up_19", "events": 99, "verdict": "survives"},
                ],
            }
        ),
        encoding="utf-8",
    )
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "latest.md").write_text(
        "tested EMA 9 and VWAP in the latest report", encoding="utf-8"
    )
    answer = KnowledgeHandler(tmp_path)("VWAP and EMA 9")
    assert "ema_vwap_eq_cross_up_9" in answer
    assert "ema_cross_up_19" not in answer
    assert "latest.md" in answer
    assert "HistData has no volume" in answer
    assert len(answer) < 3500


def test_missing_files_are_named_in_not_tested_reply(tmp_path) -> None:
    answer = KnowledgeHandler(tmp_path)("RSI 99")
    assert "missing or unreadable" in answer
    assert "unavailable" in answer


def test_reaction_fields_ema9_lessons_and_recent_are_complete(tmp_path) -> None:
    (tmp_path / "market_study.json").write_text(
        json.dumps(
            {
                "computed_at": "2026-12-14T01:00:00Z",
                "table": [
                    {
                        "instrument": "NSXUSD",
                        "event": "reject_up_ema9",
                        "direction": -1,
                        "horizon_bars": 12,
                        "events": 48,
                        "mean_atr": 0.31,
                        "years_measured": 6,
                        "years_positive": 5,
                        "verdict": "survives",
                    },
                    {
                        "instrument": "XAUUSD",
                        "event": "ema_cross_up_19",
                        "verdict": "noise",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "memory.json").write_text(
        json.dumps({"lessons": ["EMA 9 rejection survives on NSXUSD"]}), encoding="utf-8"
    )
    answer = KnowledgeHandler(tmp_path)("EMA 9")
    assert "reject_up_ema9" in answer
    assert "horizon_bars=12" in answer
    assert "mean_atr=0.31" in answer
    assert "strategies citing=none" in answer
    assert "ema_cross_up_19" not in answer
    assert "EMA 9 rejection survives" in answer
    recent = KnowledgeHandler(tmp_path)("recent")
    assert "Study verdicts" in recent
    assert "Latest lessons" in recent


def test_recent_report_date_comes_from_cycle_heading(tmp_path) -> None:
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "latest.md").write_text(
        "# Cycle 20261214T010000Z\n\nBest PF 1.2", encoding="utf-8"
    )
    answer = KnowledgeHandler(tmp_path)("recent")
    assert "2026-12-14" in answer
    assert "Cycle 20261214T010000Z" in answer


def test_router_dispatches_knowledge_without_using_model_figures() -> None:
    calls: list[tuple[str, str]] = []

    def answer(topic: str, kind: str) -> str:
        calls.append((topic, kind))
        return "file answer"

    router = ChatRouter(
        llm=None,
        control_handler=lambda _command: "control",
        knowledge_handler=answer,
    )
    # The typed route is the model boundary; the handler remains deterministic.
    result = router._answer_intent(
        RoutedIntent(intent="knowledge_question", arguments={"topic": "VWAP"}, confidence=1.0)
    )
    assert result == ("file answer", None)
    assert calls == [("VWAP", "knowledge_question")]
