"""The agent studies the market itself: what did price do after each price-action concept?

For every concept in ``trader.analysis.concepts`` (and each direction) on one instrument's in-sample
history it measures the move that followed, in ATRs and after costs, and compares it with the same
number at randomly chosen bars (a shuffled-time control).  Only reactions that are large against the
control, positive after costs, and positive in most years are offered to the strategy-idea step; the
rest are counted as noise.  It reads candles only: no broker, no orders, no gate or risk file, and
nothing from the sealed holdout.  Nothing here is a trading signal.
"""

from __future__ import annotations

import json
import math
import random
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from trader.analysis import concepts, indicators
from trader.discovery.indicator_study import t323_events
from trader.data.resample import Candle

HORIZONS = (6, 12, 36)  # bars after the event (30, 60 and 180 minutes on 5-minute bars)
MIN_EVENTS = 40
MIN_YEAR_EVENTS = 5
MIN_Z = 2.5
MIN_YEARS_POSITIVE = 4
CONTROL_DRAWS = 200


@dataclass(frozen=True)
class Reaction:
    instrument: str
    concept: str
    direction: int
    horizon_bars: int
    events: int
    mean_atr: float  # mean signed move after costs, in ATRs (for direction 0: the size of the move)
    hit_rate: float  # share of events whose move after costs was positive
    control_mean: float
    z: float  # how many control standard deviations above the control the mean is
    years_measured: int
    years_positive: int
    session: str = "all"

    @property
    def survives(self) -> bool:
        return (
            self.events >= MIN_EVENTS
            and self.mean_atr > 0
            and self.z >= MIN_Z
            and self.years_measured >= MIN_YEARS_POSITIVE + 1
            and self.years_positive >= MIN_YEARS_POSITIVE
        )


def _moves(
    candles: Sequence[Candle],
    atrs: Sequence[float | None],
    index: int,
    direction: int,
    h: int,
    cost: float,
) -> float | None:
    """Signed move from the close of the event bar to ``h`` bars later, in ATRs, after costs."""
    if index + h >= len(candles):
        return None
    unit = atrs[index]
    if not unit:
        return None
    raw = candles[index + h].close - candles[index].close
    move = abs(raw) if direction == 0 else raw * direction
    return (move - cost) / unit




def _event_session(event: concepts.Event, candles: Sequence[Candle]) -> str:
    """Assign T-323 events to four UTC session buckets; legacy concepts stay in all."""
    if not (event.concept.startswith("reject_") or event.concept.startswith("ema_vwap_eq_cross_")):
        return "all"
    stamp = candles[event.index].ts_utc
    minutes = stamp.hour * 60 + stamp.minute
    if minutes < 8 * 60:
        return "Asia"
    if minutes < 13 * 60 + 30:
        return "London"
    if minutes < 17 * 60:
        return "New York open"
    return "New York afternoon"


def reactions(
    candles: Sequence[Candle],
    instrument: str,
    *,
    cost_points: float = 0.0,
    horizons: Sequence[int] = HORIZONS,
    draws: int = CONTROL_DRAWS,
    seed: int = 1,
    include_t323: bool = True,
) -> list[Reaction]:
    """Measure every concept and the T-323 indicator slice for one instrument's candles."""
    atrs = indicators.atr(candles, 14)
    rng = random.Random(seed)
    valid = [i for i in range(len(candles)) if atrs[i]]
    groups: dict[tuple[str, int, str], list[int]] = {}
    events = concepts.all_events(candles)
    if include_t323:
        events.extend(t323_events(candles))
    for event in events:
        session = _event_session(event, candles)
        groups.setdefault((event.concept, event.direction, session), []).append(event.index)
    found: list[Reaction] = []
    for (concept, direction, session), indexes in sorted(groups.items()):
        for h in horizons:
            values = [
                (i, v)
                for i in indexes
                if (v := _moves(candles, atrs, i, direction, h, cost_points)) is not None
            ]
            if len(values) < MIN_EVENTS:
                continue
            moves = [v for _, v in values]
            mean = sum(moves) / len(moves)
            pool = [i for i in valid if i + h < len(candles)]
            means: list[float] = []
            for _ in range(draws):
                picks = rng.sample(pool, min(len(moves), len(pool)))
                sample = [
                    v
                    for i in picks
                    if (v := _moves(candles, atrs, i, direction, h, cost_points)) is not None
                ]
                means.append(sum(sample) / len(sample))
            control = sum(means) / len(means)
            spread = math.sqrt(sum((m - control) ** 2 for m in means) / len(means)) or 1e-9
            by_year: dict[int, list[float]] = {}
            for i, v in values:
                by_year.setdefault(candles[i].ts_utc.year, []).append(v)
            measured = [y for y, vs in by_year.items() if len(vs) >= MIN_YEAR_EVENTS]
            positive = [y for y in measured if sum(by_year[y]) > 0]
            found.append(
                Reaction(
                    instrument=instrument,
                    concept=concept,
                    direction=direction,
                    horizon_bars=h,
                    events=len(moves),
                    mean_atr=round(mean, 4),
                    hit_rate=round(sum(1 for v in moves if v > 0) / len(moves), 4),
                    control_mean=round(control, 4),
                    z=round((mean - control) / spread, 2),
                    years_measured=len(measured),
                    years_positive=len(positive),
                    session=session,
                )
            )
    return found


def summary(table: Sequence[Reaction], top: int = 8) -> dict[str, Any]:
    """What the idea step receives: the surviving reactions, best first, and how much was noise."""
    survivors = sorted((r for r in table if r.survives), key=lambda r: -r.z)
    return {
        "measured": len(table),
        "noise": len(table) - len(survivors),
        "survivors": [
            {
                "market": r.instrument,
                "concept": r.concept,
                "direction": {1: "bullish", -1: "bearish", 0: "either way"}[r.direction],
                "minutes_after": r.horizon_bars * 5,
                "events": r.events,
                "mean_move_atr_after_costs": r.mean_atr,
                "hit_rate": r.hit_rate,
                "z_vs_random_bars": r.z,
                "years_positive": f"{r.years_positive}/{r.years_measured}",
                "session": r.session,
            }
            for r in survivors[:top]
        ],
        "note": (
            "Moves are measured from the close of the bar where the concept becomes known, in "
            "ATRs after costs, against random bars. These are in-sample observations, not signals."
        ),
    }


class StudyStore:
    """Keeps the weekly study on disk so a cycle reads it instead of recomputing."""

    def __init__(
        self,
        path: Path,
        *,
        compute: Callable[[], list[Reaction]],
        refresh_days: int = 7,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._path = path
        self._compute = compute
        self._refresh = timedelta(days=refresh_days)
        self._clock = clock

    def _load(self) -> tuple[datetime, list[Reaction]] | None:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            stamp = datetime.fromisoformat(raw["computed_at"])
            return stamp, [Reaction(**row) for row in raw["table"]]
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _save(self, payload: Mapping[str, Any]) -> None:
        """Write atomically; an unwritable store never stops a cycle (it just recomputes)."""
        tmp = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(payload), encoding="utf-8")
            tmp.replace(self._path)  # replacing needs the folder, not the file, to be writable
        except OSError:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def current(self) -> Mapping[str, Any] | None:
        """The summary for the idea step; recomputes when missing or older than the refresh time."""
        loaded = self._load()
        now = self._clock()
        if loaded is None or now - loaded[0] > self._refresh:
            table = self._compute()
            payload = {"computed_at": now.isoformat(), "table": [asdict(r) for r in table]}
            self._save(payload)
            loaded = (now, table)
        result = summary(loaded[1])
        result["computed_at"] = loaded[0].isoformat()
        return result
