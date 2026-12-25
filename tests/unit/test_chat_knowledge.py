from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest

from trader.channels.knowledge import MAX_REPLY_CHARS, KnowledgeHandler
from trader.channels.router import ChatRouter, RoutedIntent
from trader.discovery.market_study import Reaction
from trader.discovery.memory import DiscoveryMemory
from trader.discovery.report import DiscoveryReport

VWAP_NOTE = "HistData has no volume: this is an equal-weight average, not true VWAP."
EVENTS = (
    "reject_up_ema9",
    "reject_down_ema9",
    "reject_up_vwap_eq",
    "reject_down_avwap_eq",
    "ema_vwap_eq_cross_up_9",
    "ema_cross_up_9_21",
    "ema_cross_up_19_34",
    "fair_value_gap",
)


def _row(instrument: str, concept: str, **changes: object) -> Reaction:
    values: dict[str, object] = {
        "instrument": instrument,
        "concept": concept,
        "direction": 1,
        "horizon_bars": 12,
        "events": 48,
        "mean_atr": 0.31,
        "hit_rate": 0.55,
        "control_mean": 0.0,
        "z": 1.0,
        "years_measured": 6,
        "years_positive": 5,
        "session": "London",
        "verdict": "noise",
    }
    values.update(changes)
    return Reaction(**values)  # type: ignore[arg-type]


@pytest.fixture
def state(tmp_path: Path) -> Path:
    """Files written the way the discovery worker writes them."""
    rows = [
        _row(instrument, concept, session=session, horizon_bars=horizon)
        for instrument in ("NSXUSD", "XAUUSD")
        for concept in EVENTS
        for session in ("Asia", "London", "New York open", "New York afternoon")
        for horizon in (6, 12, 36)
    ]
    rows.append(_row("XAUUSD", "reject_up_ema9", events=999, verdict="survives", direction=-1))
    study = {"computed_at": "2026-12-13T01:00:00+00:00", "table": [asdict(r) for r in rows]}
    (tmp_path / "market_study.json").write_text(json.dumps(study), encoding="utf-8")

    memory = DiscoveryMemory(tmp_path / "memory.json")
    memory.remember_lesson("EMA 9 rejection is noise on gold")
    memory.remember_url("https://example.invalid/private")
    memory.remember_query("secret query about ema 9")
    memory.remember_test(
        "hash-not-for-chat",
        name="pullback from reject_up_ema9",
        verdict="rejected",
        reason="weak",
        oos_pf=0.9,
        trades=40,
        spec={},
    )
    memory.save()

    stamp = datetime(2026, 12, 14, 1, 0, tzinfo=UTC)
    DiscoveryReport(
        cycle_id="20261214T010000Z",
        started_at=stamp,
        finished_at=stamp,
        queries=[],
        documents=[],
        hypotheses_proposed=1,
        specs_rejected_as_invalid=0,
        candidates_tested=12,
        passed_gate1=[],
        closest=[],
        rejection_reasons={},
        lessons=["Wide stops helped"],
        llm_available=True,
    ).write(tmp_path / "reports")
    return tmp_path


def test_owner_example_answers_both_items_on_both_markets(state: Path) -> None:
    answer = KnowledgeHandler(state)("VWAP and EMA 9")

    assert len(answer) <= MAX_REPLY_CHARS
    assert VWAP_NOTE in answer
    assert "market_study.json (2026-12-13)" in answer
    for title in ("VWAP, NSXUSD", "VWAP, XAUUSD", "EMA 9, NSXUSD", "EMA 9, XAUUSD"):
        block = answer.split(title, 1)[1].split("\n\n", 1)[0]
        assert "noise" in block.splitlines()[0]
        assert block.splitlines()[1].startswith("- "), title
    assert "Study rows left out: " in answer
    assert "ema_cross_up_19_34" not in answer
    assert "lesson, memory.json" in answer
    for hidden in ("example.invalid", "secret query", "hash-not-for-chat"):
        assert hidden not in answer


def test_row_says_what_was_tested_and_best_verdict_leads(state: Path) -> None:
    answer = KnowledgeHandler(state)("ema9 on gold")

    block = answer.split("XAUUSD: 1 survives", 1)[1]
    assert block.splitlines()[1] == (
        "- reject_up_ema9, bearish, London, 12 bars: 999 events, +0.310 ATR after cost, "
        "survives, 5 of 6 years positive; cited by pullback from reject_up_ema9"
    )
    assert "none cite it" in block
    assert "NSXUSD:" not in answer


def test_names_match_whole_parts_only(state: Path) -> None:
    handler = KnowledgeHandler(state)

    assert "ema_cross_up_19_34" not in handler("EMA 9")
    assert "I have not tested that: EMA 5." in handler("EMA 5")
    anchored = handler("avwap")
    assert "reject_down_avwap_eq" in anchored
    assert "reject_up_vwap_eq" not in anchored


def test_absent_name_is_not_tested_while_other_items_answer(state: Path) -> None:
    answer = KnowledgeHandler(state)("Bollinger and fair value gap")

    assert "I have not tested that: Bollinger. Searched: market_study.json (2026-12-13)" in answer
    assert "fair value gap, NSXUSD" in answer
    assert "missing or unreadable" not in answer


@pytest.mark.parametrize("topic", ["recent", "", "latest"])
def test_recent_gives_headline_lessons_and_counts(state: Path, topic: str) -> None:
    answer = KnowledgeHandler(state)(topic)

    assert "Latest report (2026-12-14): Discovery: read 0 sources" in answer
    assert "EMA 9 rejection is noise on gold" in answer
    assert "- NSXUSD: 96 noise" in answer
    assert "- XAUUSD: 1 survives, 96 noise" in answer
    assert "not tested" not in answer


def test_missing_or_broken_files_never_claim_not_tested(tmp_path: Path) -> None:
    handler = KnowledgeHandler(tmp_path)
    assert "missing or unreadable" in handler("RSI")
    (tmp_path / "market_study.json").write_text("{broken", encoding="utf-8")

    answer = handler("RSI")

    assert "missing or unreadable" in answer
    assert "not tested that" not in answer


def test_read_only_trade_evidence_is_allowlisted_and_dates_are_shown(tmp_path: Path) -> None:
    (tmp_path / "market_study.json").write_text(
        json.dumps({"computed_at": "2026-12-25T01:00:00Z", "table": []}), encoding="utf-8"
    )
    evidence = tmp_path / "evidence"
    (evidence / "t350").mkdir(parents=True)
    (evidence / "t331_loss_autopsy.md").write_text(
        "# T-331 loss autopsy\n\nRetained fields are descriptive; no causality claim.\n",
        encoding="utf-8",
    )
    (evidence / "t342_trade_paths.json").write_text(
        json.dumps({"generated_at": "2026-12-24T06:06:00Z", "no_causality_claim": True}),
        encoding="utf-8",
    )
    (evidence / "t350" / "t350_weekly_lessons.json").write_text(
        json.dumps({"generated_at": "2026-12-24T06:06:00Z", "lessons": []}),
        encoding="utf-8",
    )

    answer = KnowledgeHandler(tmp_path, evidence_dir=evidence)("loss autopsy and trade paths")

    assert "t331_loss_autopsy.md (" in answer
    assert "no causality" in answer.casefold()
    assert "t342_trade_paths.json" in answer
    assert "not tested that" not in answer.casefold()


def test_broken_study_is_named_when_other_files_answer(state: Path) -> None:
    (state / "market_study.json").write_text("{broken", encoding="utf-8")

    answer = KnowledgeHandler(state)("EMA 9")

    assert "Could not read: market_study.json." in answer
    assert "No study rows for EMA 9" in answer
    assert "EMA 9 rejection is noise on gold" in answer


def test_learning_answer_uses_fixed_glossary(tmp_path: Path) -> None:
    handler = KnowledgeHandler(tmp_path)

    assert "three-candle" in handler("fair value gap", "learning_question")
    assert "exponential moving average" in handler("EMA 9", "learning_question")
    assert "not in the glossary" in handler("made up concept", "learning_question")


class _Model:
    def __init__(self, intent: str) -> None:
        self.intent = intent
        self.calls = 0

    async def complete(self, role: str, messages: object, schema: type[RoutedIntent]) -> object:
        self.calls += 1
        return RoutedIntent(
            intent=self.intent,  # type: ignore[arg-type]
            arguments={"topic": "EMA 9", "answer": "win rate 93 percent"},
            confidence=1.0,
        )


@pytest.mark.parametrize("intent", ["knowledge_question", "learning_question"])
def test_router_answers_from_files_and_never_from_model_figures(state: Path, intent: str) -> None:
    model = _Model(intent)
    router = ChatRouter(
        llm=model,
        control_handler=lambda _command: "control",
        knowledge_handler=KnowledgeHandler(state),
    )

    reply = asyncio.run(router.route("what do you know about ema 9?")).reply

    assert model.calls == 1
    assert "93" not in reply
    assert ("reject_up_ema9" in reply) == (intent == "knowledge_question")


@pytest.mark.parametrize("text", ["stop", "/kill", "pause", "please halt trading"])
def test_control_words_never_reach_the_model(state: Path, text: str) -> None:
    model = _Model("knowledge_question")
    router = ChatRouter(
        llm=model,
        control_handler=lambda _command: "control",
        knowledge_handler=KnowledgeHandler(state),
    )

    asyncio.run(router.route(text))

    assert model.calls == 0
