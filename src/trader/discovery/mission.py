"""The mission board: one research goal the owner gave the discovery agent.

The Telegram process starts and stops a mission; the discovery process reads the goal, counts its
cycles and ends the mission on a Gate 1 pass.  Both share one small JSON file under a lock.  A
mission only steers what the agent reads and proposes.  It changes no gate, limit or setting, and
starting or stopping it never touches trading.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ValidationError

from trader.discovery.report import DiscoveryReport, RankedCandidate

DEFAULT_STATE_DIR = "/workspace/state/discovery"
MIN_GOAL_CHARS = 8
MAX_GOAL_CHARS = 300
# First words that read as a safety request.  They never become a research goal.
_SAFETY_WORDS = frozenset(
    {"stop", "kill", "pause", "halt", "resume", "flatten", "close", "panic", "emergency"}
)
_TRADING_NOTE = "Trading is not affected; /pause, /stop and /kill control trading."
_USAGE = (
    "Send /discover <goal> to give the research agent a goal, /discover status to follow it, "
    "or /discover stop to end it."
)


def state_dir() -> Path:
    return Path(os.environ.get("DISCOVERY_STATE_DIR", DEFAULT_STATE_DIR))


class Mission(BaseModel):
    id: str
    goal: str
    status: str  # active | passed | stopped
    started_at: datetime
    ended_at: datetime | None = None
    cycles: int = 0
    candidates_tested: int = 0
    passed: int = 0
    best: RankedCandidate | None = None  # the pass that ended it, otherwise the closest miss


class MissionBoard:
    def __init__(
        self, path: str | Path, *, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    ) -> None:
        self.path = Path(path)
        self._clock = clock

    # -- read --------------------------------------------------------------------------------
    def current(self) -> Mission | None:
        """The last mission; None when there is none or the file cannot be read."""
        try:
            return Mission.model_validate_json(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, ValidationError):
            return None

    def active(self) -> Mission | None:
        mission = self.current()
        return mission if mission is not None and mission.status == "active" else None

    # -- write -------------------------------------------------------------------------------
    def start(self, goal: str) -> tuple[Mission, Mission | None]:
        """Begin a mission; returns it and the active one it replaced, if any."""
        with self._locked():
            replaced = self.active()
            now = self._clock()
            mission = Mission(id=uuid.uuid4().hex, goal=goal, status="active", started_at=now)
            self._save(mission)
        return mission, replaced

    def stop(self) -> Mission | None:
        with self._locked():
            mission = self.active()
            if mission is None:
                return None
            mission.status = "stopped"
            mission.ended_at = self._clock()
            self._save(mission)
        return mission

    def record_cycle(self, mission_id: str, report: DiscoveryReport) -> Mission | None:
        """Add one finished cycle.  A mission stopped or replaced meanwhile is left alone."""
        with self._locked():
            mission = self.active()
            if mission is None or mission.id != mission_id:
                return None
            mission.cycles += 1
            mission.candidates_tested += report.candidates_tested
            if report.passed_gate1:
                mission.status = "passed"
                mission.ended_at = self._clock()
                mission.passed = len(report.passed_gate1)
                mission.best = report.passed_gate1[0]
            elif report.closest and (
                mission.best is None
                or (report.closest[0].oos_pf or 0.0) > (mission.best.oos_pf or 0.0)
            ):
                mission.best = report.closest[0]
            self._save(mission)
        return mission

    @contextmanager
    def _locked(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path.with_suffix(".lock"), "a", encoding="utf-8") as handle:
            if sys.platform != "win32":  # the container is Linux; this keeps imports portable
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX)  # released when the file closes
            yield

    def _save(self, mission: Mission) -> None:
        handle, name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(mission.model_dump(mode="json"), stream, indent=1)
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)


def clean_goal(text: str) -> str:
    printable = "".join(char if char.isprintable() else " " for char in text)
    return " ".join(printable.split())


def handle_command(board: MissionBoard, command: str) -> str:
    """Answer ``/discover ...``.  Deterministic: no model reads the command."""
    argument = clean_goal(command.partition(" ")[2])
    word = argument.lower().rstrip(".!?")
    if not argument or word == "status":
        return status_text(board)
    if word == "stop":
        stopped = board.stop()
        if stopped is None:
            return f"No mission is active. {_TRADING_NOTE}"
        return (
            f"Mission stopped: {stopped.goal}\nResearch carries on without a goal. {_TRADING_NOTE}"
        )
    if word.split()[0] in _SAFETY_WORDS:
        return f"No mission was started or changed. {_TRADING_NOTE} {_USAGE}"
    if not MIN_GOAL_CHARS <= len(argument) <= MAX_GOAL_CHARS:
        return (
            f"No mission was started: describe the goal in {MIN_GOAL_CHARS} to "
            f"{MAX_GOAL_CHARS} characters."
        )
    mission, replaced = board.start(argument)
    lines = [f"Mission started: {mission.goal}"]
    if replaced is not None:
        lines.append(f"It replaces: {replaced.goal}")
    lines.append(
        "The next research cycle that starts will use it. It ends when a strategy passes Gate 1 "
        "or you send /discover stop. Nothing is traded or promoted by a mission."
    )
    lines += _runner_notes(board)
    return "\n".join(lines)


def status_text(board: MissionBoard) -> str:
    mission = board.current()
    if mission is None:
        return "\n".join(["No mission yet. " + _USAGE, *_runner_notes(board)])
    state = {"active": "active", "passed": "ended with a Gate 1 pass", "stopped": "stopped"}
    lines = [
        f"Mission {state.get(mission.status, mission.status)}: {mission.goal}",
        f"Started {_when(mission.started_at)}"
        + (f", ended {_when(mission.ended_at)}" if mission.ended_at else ""),
        f"Cycles: {mission.cycles}; strategies tested: {mission.candidates_tested}.",
    ]
    if mission.best is not None:
        label = "Passed" if mission.status == "passed" else "Closest so far"
        lines.append(f"{label}: {_describe(mission.best)}")
    elif mission.status == "active":
        lines.append("No finished cycle with a result yet.")
    if mission.status == "active":
        lines += _runner_notes(board)
    else:
        lines.append(_USAGE)
    return "\n".join(lines)


def completion_text(mission: Mission, report_path: Path) -> str:
    best = _describe(mission.best) if mission.best else "-"
    return (
        f"Mission complete: {mission.goal}\n"
        f"{mission.passed} strategy(ies) passed Gate 1 after {mission.cycles} cycle(s) and "
        f"{mission.candidates_tested} strategies tested.\n"
        f"Best: {best}\n"
        "This is only a candidate for paper trading. Nothing was traded or promoted.\n"
        f"Full report: {report_path}"
    )


def _describe(row: RankedCandidate) -> str:
    return (
        f"{row.name} on {row.instrument} {row.timeframe_minutes}m "
        f"(OOS PF {_number(row.oos_pf)}, holdout PF {_number(row.holdout_pf)}, "
        f"trades {row.trades if row.trades is not None else '-'}; {row.reason or row.verdict})"
    )


def _runner_notes(board: MissionBoard) -> list[str]:
    notes = []
    enabled = os.environ.get("DISCOVERY_AGENT_ENABLED", "true").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        notes.append("Note: the discovery agent is switched off, so no cycle will run.")
    if (board.path.parent / "stop").exists():
        notes.append("Note: the discovery stop file is present, so cycles are skipped.")
    return notes


def _number(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def _when(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
