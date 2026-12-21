from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from trader.runtime.market_watch import MarketWatcher


class _Client:
    def __init__(self) -> None:
        self.status = "TRADEABLE"

    def market_details(self, epic: str) -> dict[str, Any]:
        return {"snapshot": {"marketStatus": self.status}, "instrument": {"epic": epic}}


def test_alerts_once_on_close_and_once_on_open_but_not_on_first_look() -> None:
    client, sent = _Client(), []
    watcher = MarketWatcher(client, ["US100"], sent.append)
    now = datetime(2026, 10, 28, 22, 0, tzinfo=UTC)
    watcher.poll(now)
    watcher.poll(now)
    assert sent == []
    client.status = "CLOSED"
    watcher.poll(now)
    watcher.poll(now)
    assert len(sent) == 1 and sent[0].startswith("MARKET CLOSED US100 at Thu 01:00 Riyadh")
    client.status = "TRADEABLE"
    watcher.poll(now)
    assert len(sent) == 2 and sent[1].startswith("MARKET OPEN US100")


def test_unknown_status_and_lookup_errors_stay_silent() -> None:
    class Broken:
        def market_details(self, epic: str) -> dict[str, Any]:
            raise RuntimeError("down")

    sent: list[str] = []
    MarketWatcher(Broken(), ["US100"], sent.append).poll()
    client = _Client()
    client.status = "EDITS_ONLY"
    MarketWatcher(client, ["US100"], sent.append).poll()
    assert sent == []


def test_disk_watcher_warns_at_each_threshold_and_repeats_after_window() -> None:
    from trader.runtime.market_watch import DiskWatcher

    sent: list[str] = []
    clock = {"t": 0.0}
    state = {"used": 50}
    watcher = DiskWatcher(
        sent.append,
        usage=lambda _path: (100 * 10**9, state["used"] * 10**9, (100 - state["used"]) * 10**9),
        clock=lambda: clock["t"],
        repeat_seconds=3600,
    )
    watcher.poll()
    assert sent == []
    state["used"] = 85
    watcher.poll()
    watcher.poll()
    assert len(sent) == 2
    assert "Warning threshold 75%" in sent[0]
    assert "Warning threshold 85%" in sent[1]
    clock["t"] = 4000.0
    watcher.poll()
    assert len(sent) == 4


def test_disk_watcher_pauses_only_nonessential_jobs_at_90_percent() -> None:
    from trader.runtime.market_watch import DiskWatcher

    sent: list[str] = []
    paused: list[bool] = []
    state = {"used": 90}
    watcher = DiskWatcher(
        sent.append,
        on_nonessential_pause=lambda: paused.append(True),
        usage=lambda _path: (100 * 10**9, state["used"] * 10**9, (100 - state["used"]) * 10**9),
    )

    watcher.poll()
    watcher.poll()
    assert paused == [True]
    assert len(sent) == 3
    assert "Non-essential research jobs are paused" in sent[-1]
    assert "trading and the kill switch are unchanged" in sent[-1]


def test_disk_watcher_resolves_lab_manager_created_after_watcher() -> None:
    from trader.runtime.market_watch import DiskWatcher

    sent: list[str] = []
    state = {"used": 90, "manager": None}
    watcher = DiskWatcher(
        sent.append,
        on_nonessential_pause=lambda: getattr(
            state["manager"], "pause_nonessential", lambda: None
        )(),
        usage=lambda _path: (100 * 10**9, state["used"] * 10**9, (100 - state["used"]) * 10**9),
    )

    class Manager:
        def __init__(self) -> None:
            self.paused = False

        def pause_nonessential(self) -> None:
            self.paused = True

    state["manager"] = Manager()
    watcher.poll()
    assert state["manager"].paused is True
