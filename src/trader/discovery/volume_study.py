"""T-337: does real volume add anything? Read-only study on HistData prices + Alpaca ETF volume.

Prices come from the HistData minute lake, volume from the Alpaca QQQ/GLD minute bars (ETF proxies
for US100 and Gold).  Minutes are read one month at a time; only finished bars are kept.
Features use only information known at the close of the signal bar.  A definition survives only if
the 2020-2023 selection period passes the usual bar (>= 40 events, mean > 0 after cost, z against
same-session random bars above the multiple-test cut-off, at least three positive years) and the
sealed 2024-2025 holdout is also positive.  Events overlap in time, so z is overstated; treat the
output as a screen, not a signal.  No broker, no order, no setting is touched.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import NormalDist, median
from typing import Any
from zoneinfo import ZoneInfo

HORIZONS = (6, 12, 36)
COSTS = {"NSXUSD": (4.0, 6.0), "XAUUSD": (1.6, 2.4)}  # price points, lab and stress cost
SELECTION_YEARS = range(2020, 2024)
HOLDOUT_YEARS = range(2024, 2026)
MIN_EVENTS = 40
MIN_POSITIVE_YEARS = 3
ATR_BARS = 14
RELVOL_SESSIONS = 20
NEW_YORK = ZoneInfo("America/New_York")


@dataclass(frozen=True, slots=True)
class Bar:
    start: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float | None  # None when the volume feed does not cover the whole bar


def session_label(stamp: datetime) -> str | None:
    """Regular US hours only: open (first hour), mid, close (last 90 minutes); else None."""
    local = stamp.astimezone(NEW_YORK)
    minute = local.hour * 60 + local.minute
    if not 9 * 60 + 30 <= minute < 16 * 60:
        return None
    if minute < 10 * 60 + 30:
        return "open"
    return "close" if minute >= 14 * 60 + 30 else "mid"


def build_bars(
    prices: dict[datetime, tuple[float, float, float, float]],
    volumes: dict[datetime, float],
    timeframe: int,
) -> list[Bar]:
    """Resample minute prices into complete UTC-aligned bars; volume only if every minute has it."""
    groups: dict[datetime, list[datetime]] = defaultdict(list)
    for minute in prices:
        epoch = int(minute.timestamp()) // 60
        groups[
            minute.replace(minute=0, second=0)
            + timedelta(minutes=(epoch % 60) // timeframe * timeframe)
        ].append(minute)
    bars: list[Bar] = []
    for start in sorted(groups):
        minutes = sorted(groups[start])
        if len(minutes) != timeframe:
            continue
        vol = sum(volumes[m] for m in minutes) if all(m in volumes for m in minutes) else None
        bars.append(
            Bar(
                start,
                prices[minutes[0]][0],
                max(prices[m][1] for m in minutes),
                min(prices[m][2] for m in minutes),
                prices[minutes[-1]][3],
                vol,
            )
        )
    return bars


class Features:
    """Streaming feature state; ``update`` returns the (definition, side) events of the new bar."""

    def __init__(self) -> None:
        self.prev_close: float | None = None
        self.ranges: deque[float] = deque(maxlen=ATR_BARS)
        self.atr: float | None = None
        self.ema9: float | None = None
        self.prev_ema_gap: float | None = None
        self.prev_vwap_gap: float | None = None
        self.context: dict[str, float | None] = {}
        self.vwap_day: object = None
        self.pv = 0.0
        self.vol = 0.0
        self.history: dict[tuple[int, int], deque[float]] = defaultdict(
            lambda: deque(maxlen=RELVOL_SESSIONS)
        )

    def update(self, bar: Bar) -> list[tuple[str, int]]:
        true_range = bar.high - bar.low
        if self.prev_close is not None:
            true_range = max(
                true_range, abs(bar.high - self.prev_close), abs(bar.low - self.prev_close)
            )
        self.ranges.append(true_range)
        self.atr = sum(self.ranges) / len(self.ranges) if len(self.ranges) == ATR_BARS else None
        self.ema9 = bar.close if self.ema9 is None else self.ema9 + (bar.close - self.ema9) * 0.2
        self.prev_close = bar.close
        if session_label(bar.start) is None or bar.volume is None or bar.volume <= 0:
            self.prev_vwap_gap = self.prev_ema_gap = None
            return []
        local = bar.start.astimezone(NEW_YORK)
        if self.vwap_day != local.date():
            self.vwap_day, self.pv, self.vol = local.date(), 0.0, 0.0
        typical = (bar.high + bar.low + bar.close) / 3
        self.pv += typical * bar.volume
        self.vol += bar.volume
        vwap = self.pv / self.vol
        bucket = (local.hour, local.minute)
        past = self.history[bucket]
        relvol = bar.volume / median(past) if len(past) >= 5 and median(past) > 0 else None
        past.append(bar.volume)
        vwap_gap = bar.close - vwap
        ema_gap = self.ema9 - vwap
        events: list[tuple[str, int]] = []
        if relvol is not None:
            up = 1 if bar.close > bar.open else -1 if bar.close < bar.open else 0
            if relvol >= 2 and up:
                events += [("spike_follow", up), ("spike_fade", -up)]
            for name, gap, prev in (
                ("vwap_cross", vwap_gap, self.prev_vwap_gap),
                ("ema9_vwap_cross", ema_gap, self.prev_ema_gap),
            ):
                if prev is None or gap == 0 or prev == 0 or (gap > 0) == (prev > 0):
                    continue
                side = 1 if gap > 0 else -1
                events.append(
                    (
                        f"{name}_{'volume' if relvol >= 1.5 else 'thin' if relvol < 1 else 'mid'}",
                        side,
                    )
                )
        self.prev_vwap_gap, self.prev_ema_gap = vwap_gap, ema_gap
        atr = self.atr
        self.context = {
            "relvol": relvol,
            "vwap_gap_atr": vwap_gap / atr if atr else None,
            "ema_gap_atr": ema_gap / atr if atr else None,
            "atr": atr,
        }
        return events


class Tally:
    """Per-year sums for event moves (by definition and side) and for the same-session control."""

    def __init__(self) -> None:
        self.events: dict[tuple[str, int, int, int], list[float]] = defaultdict(lambda: [0, 0.0])
        self.control: dict[tuple[int, int, str, int], list[float]] = defaultdict(
            lambda: [0, 0.0, 0.0]
        )

    def add_event(self, name: str, side: int, horizon: int, year: int, move: float) -> None:
        cell = self.events[(name, side, horizon, year)]
        cell[0] += 1
        cell[1] += move

    def add_control(self, horizon: int, year: int, session: str, side: int, move: float) -> None:
        cell = self.control[(horizon, year, session, side)]
        cell[0] += 1
        cell[1] += move
        cell[2] += move * move


def stream_bars(bars: Iterable[Bar], timeframe: int, cost: float, tally: Tally) -> int:
    """Walk the bars once, resolving each event or control sample when its horizon bar arrives."""
    features = Features()
    window: deque[tuple[Bar, float | None, list[tuple[str, int]], str | None]] = deque(
        maxlen=max(HORIZONS) + 1
    )
    count = 0
    for bar in bars:
        events = features.update(bar)
        session = session_label(bar.start)
        for horizon in HORIZONS:
            if len(window) < horizon:
                continue
            origin, atr, origin_events, origin_session = window[-horizon]
            if atr is None or origin_session is None:
                continue
            if bar.start - origin.start != timedelta(minutes=timeframe * horizon):
                continue
            raw = (bar.close - origin.close) / atr
            year = origin.start.year
            for side in (1, -1):
                move = side * raw - cost / atr
                tally.add_control(horizon, year, origin_session, side, move)
            for name, side in origin_events:
                tally.add_event(name, side, horizon, year, side * raw - cost / atr)
        window.append((bar, features.atr, events, session))
        count += 1
    return count


def _pooled(tally: Tally, key: tuple[str, int, int], years: Iterable[int]) -> tuple[int, float]:
    n = 0
    total = 0.0
    for year in years:
        cell = tally.events.get((*key, year))
        if cell:
            n += int(cell[0])
            total += cell[1]
    return n, total


def evaluate(tally: Tally, timeframe: int, definitions: int) -> list[dict[str, Any]]:
    """Turn tallies into rows with selection and holdout results and the survive verdict."""
    cutoff = NormalDist().inv_cdf(1 - 0.05 / max(1, definitions))
    keys = sorted({(n, s, h) for (n, s, h, _y) in tally.events})
    rows: list[dict[str, Any]] = []
    for name, side, horizon in keys:
        sel_n, sel_sum = _pooled(tally, (name, side, horizon), SELECTION_YEARS)
        hold_n, hold_sum = _pooled(tally, (name, side, horizon), HOLDOUT_YEARS)
        sel_mean = sel_sum / sel_n if sel_n else None
        hold_mean = hold_sum / hold_n if hold_n else None
        control_n = control_sum = control_sq = 0.0
        for (h, year, _sess, s), (n, total, square) in tally.control.items():
            if h == horizon and s == side and year in SELECTION_YEARS:
                control_n += n
                control_sum += total
                control_sq += square
        z = None
        if sel_mean is not None and control_n > 1 and sel_n > 0:
            c_mean = control_sum / control_n
            variance = max(control_sq / control_n - c_mean * c_mean, 1e-12)
            z = (sel_mean - c_mean) / math.sqrt(variance / sel_n)
        years_positive = years_measured = 0
        for year in SELECTION_YEARS:
            cell = tally.events.get((name, side, horizon, year))
            if cell and cell[0] >= 5:
                years_measured += 1
                years_positive += cell[1] > 0
        survives = bool(
            sel_n >= MIN_EVENTS
            and sel_mean is not None
            and sel_mean > 0
            and z is not None
            and z >= cutoff
            and years_positive >= MIN_POSITIVE_YEARS
            and hold_mean is not None
            and hold_n >= 10
            and hold_mean > 0
        )
        rows.append(
            {
                "definition": name,
                "side": "long" if side > 0 else "short",
                "timeframe_minutes": timeframe,
                "horizon_bars": horizon,
                "minutes_after": horizon * timeframe,
                "selection_events": sel_n,
                "selection_mean_atr": sel_mean,
                "z_vs_random_bars": z,
                "years_positive": f"{years_positive}/{years_measured}",
                "holdout_events": hold_n,
                "holdout_mean_atr": hold_mean,
                "survives": survives,
            }
        )
    return rows


def _month_paths(root: Path) -> Iterator[Path]:
    yield from sorted(root.glob("*/*.parquet"))


def read_minutes(
    hist_root: Path, alpaca_root: Path
) -> Iterator[tuple[dict[datetime, tuple[float, float, float, float]], dict[datetime, float]]]:
    """Yield (prices, volumes) one month at a time, in time order."""
    import pyarrow.parquet as pq  # type: ignore[import-untyped]

    for path in _month_paths(hist_root):
        prices = {
            row["ts_utc"].astimezone(UTC): (row["open"], row["high"], row["low"], row["close"])
            for row in pq.read_table(
                path, columns=["ts_utc", "open", "high", "low", "close"]
            ).to_pylist()
        }
        volumes: dict[datetime, float] = {}
        alpaca_path = alpaca_root / path.parent.name / path.name
        if alpaca_path.exists():
            volumes = {
                row["ts_utc"].astimezone(UTC): float(row["volume"])
                for row in pq.read_table(alpaca_path, columns=["ts_utc", "volume"]).to_pylist()
            }
        yield prices, volumes


def run(
    lake: Path,
    instrument: str,
    timeframe: int,
    reader: Callable[..., Iterable[Any]] = read_minutes,
) -> dict[str, Any]:
    lab_cost, stress_cost = COSTS[instrument]
    results: dict[str, Any] = {
        "instrument": instrument,
        "timeframe_minutes": timeframe,
        "costs": {},
    }
    for label, cost in (("lab", lab_cost), ("stress", stress_cost)):
        tally = Tally()
        bars_seen = 0
        carry: list[Bar] = []
        for prices, volumes in reader(
            lake / instrument / "1m", lake / "alpaca" / instrument / "1m"
        ):
            month_bars = build_bars(prices, volumes, timeframe)
            carry.extend(month_bars)
        bars_seen = stream_bars(carry, timeframe, cost, tally)
        definitions = len({(n, s) for (n, s, _h, _y) in tally.events}) * len(HORIZONS)
        rows = evaluate(tally, timeframe, definitions)
        results["costs"][label] = {
            "cost_points": cost,
            "bars": bars_seen,
            "rows": rows,
            "survivors": [r for r in rows if r["survives"]],
        }
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--instruments", nargs="*", default=sorted(COSTS))
    parser.add_argument("--timeframes", nargs="*", type=int, default=[3, 5])
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    summary: list[dict[str, Any]] = []
    for instrument in args.instruments:
        for timeframe in args.timeframes:
            result = run(args.lake, instrument, timeframe)
            (args.out / f"t337_{instrument}_{timeframe}m.json").write_text(json.dumps(result))
            summary.append(
                {
                    "instrument": instrument,
                    "timeframe_minutes": timeframe,
                    **{
                        f"survivors_{label}": len(block["survivors"])
                        for label, block in result["costs"].items()
                    },
                }
            )
    (args.out / "t337_summary.json").write_text(json.dumps({"runs": summary, "broker_calls": 0}))
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
