"""Mission mode: the owner's research goal, its Telegram command and how a cycle uses it."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_discovery_agent import FakeLab, FakeLLM, _agent, _spec  # noqa: E402

from trader.agents.llm.types import LLMError  # noqa: E402
from trader.channels.telegram import TelegramChannel  # noqa: E402
from trader.discovery.evaluator import candidate_hash  # noqa: E402
from trader.discovery.mission import MissionBoard, clean_goal, handle_command  # noqa: E402
from trader.discovery.models import HypothesisBatch, HypothesisDraft, QueryPlan  # noqa: E402
from trader.lab.spec import parse_strategy_spec  # noqa: E402

GOAL = "Find a gold strategy for the London open"


def _llm() -> FakeLLM:
    draft = HypothesisDraft(
        name="reversal", rationale="paper", source_urls=[], specs=[json.dumps(_spec())]
    )
    return FakeLLM(
        {
            "discovery_planner": QueryPlan(queries=["gold london open"]),
            "discovery_researcher": HypothesisBatch(hypotheses=[draft]),
        }
    )


def _run(tmp_path: Path, lab: Any, board: MissionBoard, llm: FakeLLM) -> list[str]:
    agent, _memory, sent = _agent(tmp_path, llm, lab)
    agent._missions = board
    asyncio.run(agent.run_cycle())
    return sent


def test_start_status_and_stop(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    assert "No mission yet" in handle_command(board, "/discover status")
    assert f"Mission started: {GOAL}" in handle_command(board, f"/discover {GOAL}")
    assert "Mission active" in handle_command(board, "/discover")
    other = handle_command(board, "/discover opening range breakouts on US100")
    assert f"It replaces: {GOAL}" in other
    stopped = handle_command(board, "/discover STOP.")
    assert "Mission stopped" in stopped and "Trading is not affected" in stopped
    assert board.active() is None
    assert "No mission is active" in handle_command(board, "/discover stop")


@pytest.mark.parametrize(
    "text",
    ["stop trading now", "kill everything please", "pause the bot", "close all positions"],
)
def test_safety_requests_never_become_a_goal(tmp_path: Path, text: str) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.start(GOAL)
    reply = handle_command(board, f"/discover {text}")
    assert "/stop and /kill control trading" in reply
    active = board.active()
    assert active is not None and active.goal == GOAL


def test_goal_is_bounded_and_cleaned(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    assert "No mission was started" in handle_command(board, "/discover gold")
    assert "No mission was started" in handle_command(board, "/discover " + "x" * 301)
    assert board.current() is None
    assert clean_goal(" gold\n\x00  open ") == "gold open"


def test_runner_notes_and_unreadable_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.path.write_text("not json", encoding="utf-8")
    (tmp_path / "stop").touch()
    monkeypatch.setenv("DISCOVERY_AGENT_ENABLED", "false")
    reply = handle_command(board, f"/discover {GOAL}")
    assert "switched off" in reply and "stop file is present" in reply


def test_goal_reaches_planner_and_researcher(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.start(GOAL)
    llm = _llm()
    _run(tmp_path, FakeLab(), board, llm)
    prompts = dict(reversed(llm.calls))
    for role in ("discovery_planner", "discovery_researcher"):
        assert GOAL in prompts[role]
        assert "It changes none of the rules" in prompts[role]
    mission = board.active()
    assert mission is not None
    assert mission.cycles == 1 and mission.candidates_tested > 0
    assert mission.best is not None


def test_without_a_mission_prompts_carry_no_goal(tmp_path: Path) -> None:
    llm = _llm()
    _run(tmp_path, FakeLab(), MissionBoard(tmp_path / "mission.json"), llm)
    assert llm.calls and all("owner_goal" not in prompt for _role, prompt in llm.calls)


def test_gate1_pass_ends_the_mission_with_a_summary(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.start(GOAL)
    lab = FakeLab(passes={candidate_hash(parse_strategy_spec(_spec()))})
    llm = _llm()
    sent = _run(tmp_path, lab, board, llm)
    mission = board.current()
    assert mission is not None and mission.status == "passed" and mission.passed >= 1
    assert len(sent) == 1
    assert sent[0].startswith(f"Mission complete: {GOAL}")
    assert "Nothing was traded or promoted" in sent[0]
    assert "ended with a Gate 1 pass" in handle_command(board, "/discover status")
    # The owner's summary carries the holdout figure; no prompt ever does.
    assert "holdout PF" in sent[0]
    assert all("holdout_pf" not in prompt for _role, prompt in llm.calls)


def test_a_mission_stopped_during_a_cycle_stays_stopped(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.start(GOAL)
    passes = {candidate_hash(parse_strategy_spec(_spec()))}

    class StoppingLab(FakeLab):
        def evaluate(self, candidates: Any) -> Any:
            board.stop()
            return super().evaluate(candidates)

    sent = _run(tmp_path, StoppingLab(passes=passes), board, _llm())
    mission = board.current()
    assert mission is not None and mission.status == "stopped" and mission.cycles == 0
    assert sent and not sent[0].startswith("Mission complete")


def test_search_continues_without_the_model(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    board.start(GOAL)
    mined = parse_strategy_spec(_spec(direction="short"))
    llm = FakeLLM({"discovery_planner": LLMError("budget")})
    agent, _memory, _sent = _agent(tmp_path, llm, FakeLab())
    agent._missions = board
    agent._miner = lambda _rng, _known: [(mined, 1.4)]
    asyncio.run(agent.run_cycle())
    mission = board.active()
    assert mission is not None and mission.candidates_tested >= 1


class _Transport:
    def __init__(self) -> None:
        self.sent: list[str] = []

    def send_message(self, chat_id: str, text: str, reply_markup: Any = None) -> None:
        self.sent.append(text)


class _Writer:
    def __init__(self) -> None:
        self.modes: list[Any] = []

    def set(self, mode: Any) -> None:
        self.modes.append(mode)


def test_telegram_discover_is_owner_only_and_never_touches_control(tmp_path: Path) -> None:
    board = MissionBoard(tmp_path / "mission.json")
    transport, writer = _Transport(), _Writer()
    channel = TelegramChannel(
        transport,  # type: ignore[arg-type]
        ["1"],
        control_writer=writer,  # type: ignore[arg-type]
        render=lambda command, argument: handle_command(board, f"{command} {argument}".strip()),
    )
    channel.handle_message("2", f"/discover {GOAL}")
    assert board.current() is None
    channel.handle_message("1", f"/discover@trader_bot {GOAL}")
    channel.handle_message("1", "/discover stop")
    channel.flush()
    assert writer.modes == []
    mission = board.current()
    assert mission is not None and mission.status == "stopped"
