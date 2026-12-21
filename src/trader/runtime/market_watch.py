"""Tell the owner once when a market closes and once when it opens (broker status)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from trader.data.market_hours import MarketHours

LOGGER = logging.getLogger(__name__)
OWNER_ZONE = ZoneInfo("Asia/Riyadh")


def _stamp(value: datetime) -> str:
    return value.astimezone(OWNER_ZONE).strftime("%a %H:%M Riyadh")


class MarketWatcher:
    """Poll the broker's marketStatus; alert only on a change (never on the first look)."""

    def __init__(self, client: Any, epics: list[str], alert: Callable[[str], None]) -> None:
        self._client = client
        self._epics = list(epics)
        self._alert = alert
        self._last: dict[str, bool] = {}

    def poll(self, now: datetime | None = None) -> None:
        now = now or datetime.now(UTC)
        for epic in self._epics:
            try:
                details = self._client.market_details(epic)
                snapshot = details.get("snapshot") if hasattr(details, "get") else None
                status = str(snapshot.get("marketStatus", "")).upper() if snapshot else ""
            except Exception:  # noqa: BLE001 - a lookup failure must not raise alerts
                LOGGER.warning("market status lookup failed epic=%s", epic)
                continue
            if status not in {"TRADEABLE", "CLOSED"}:
                continue
            is_open = status == "TRADEABLE"
            previous = self._last.get(epic)
            self._last[epic] = is_open
            if previous is None or previous == is_open:
                continue
            self._alert(self._message(epic, is_open, details, now))

    @staticmethod
    def _message(epic: str, is_open: bool, details: Any, now: datetime) -> str:
        try:
            hours = MarketHours.from_market_details(details)
        except Exception:  # noqa: BLE001 - hours are an extra
            hours = None
        if is_open:
            text = f"MARKET OPEN {epic} at {_stamp(now)}. Bot is trading it again."
            try:
                if hours is not None:
                    text += f"\nNext close: {_stamp(hours.next_close(now))}"
            except Exception:  # noqa: BLE001
                pass
            return text
        text = f"MARKET CLOSED {epic} at {_stamp(now)}. No new entries until it reopens."
        try:
            if hours is not None:
                text += f"\nReopens: {_stamp(hours.next_open(now))}"
        except Exception:  # noqa: BLE001
            pass
        return text + "\nOpen positions keep their stop and targets."


class DiskWatcher:
    """Warn on disk pressure and pause only non-essential research at 90%."""

    DEFAULT_THRESHOLDS = (75.0, 85.0, 90.0)

    def __init__(
        self,
        alert: Callable[[str], None],
        *,
        path: str = "/",
        thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
        repeat_seconds: float = 6 * 3600,
        usage: Callable[[str], Any] | None = None,
        clock: Callable[[], float] | None = None,
        on_nonessential_pause: Callable[[], None] | None = None,
    ) -> None:
        import shutil
        import time

        clean = tuple(sorted({float(value) for value in thresholds if 0 < float(value) <= 100}))
        if not clean:
            raise ValueError("disk thresholds must contain a value between 0 and 100")
        self._alert = alert
        self._path = path
        self._thresholds = clean
        self._repeat = max(0.0, float(repeat_seconds))
        self._usage = usage or shutil.disk_usage
        self._clock = clock or time.monotonic
        self._on_nonessential_pause = on_nonessential_pause
        self._last_alert: dict[float, float] = {}
        self._nonessential_paused = False

    def poll(self) -> None:
        try:
            total, used, free = self._usage(self._path)[:3]
        except (OSError, TypeError, ValueError):
            return
        if not total or total <= 0:
            return
        pct = used / total * 100
        if pct < self._thresholds[0]:
            self._last_alert.clear()
            self._nonessential_paused = False
            return

        now = self._clock()
        for threshold in self._thresholds:
            if pct < threshold:
                continue
            previous = self._last_alert.get(threshold)
            if previous is not None and now - previous < self._repeat:
                continue
            self._last_alert[threshold] = now
            if threshold >= 90 and not self._nonessential_paused:
                self._nonessential_paused = True
                callback = self._on_nonessential_pause
                if callback is not None:
                    try:
                        callback()
                    except Exception:  # noqa: BLE001 - disk warning must never stop trading
                        LOGGER.warning("non-essential research pause failed", exc_info=True)
                message = (
                    f"DISK {pct:.0f}% FULL, {free / 1e9:.1f} GB free. "
                    "Non-essential research jobs are paused; trading and the "
                    "kill switch are unchanged."
                )
            else:
                message = (
                    f"DISK {pct:.0f}% FULL, {free / 1e9:.1f} GB free. "
                    f"Warning threshold {threshold:.0f}% reached; clean only safe unused artifacts."
                )
            self._alert(message)
