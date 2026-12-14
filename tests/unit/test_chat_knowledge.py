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
    assert "I have not tested RSI 99" in handler("RSI 99")


def test_learning_answer_uses_fixed_glossary(tmp_path) -> None:
    answer = KnowledgeHandler(tmp_path)("fair value gap", "learning_question")
    assert "three-candle" in answer
    assert "fixed concept glossary" in answer
    assert "not in the glossary" in KnowledgeHandler(tmp_path)(
        "made up concept", "learning_question"
    )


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

