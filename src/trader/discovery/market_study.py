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
from trader.data.resample import Candle
from trader.discovery.indicator_study import t323_events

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
    mean_atr: float | None  # mean signed move after costs, when enough events were measured
    hit_rate: float | None  # share of events whose move after costs was positive
    control_mean: float | None
    z: float | None  # how many control standard deviations above the control the mean is
    years_measured: int
    years_positive: int
    session: str = "all"
    verdict: str | None = None
    tested_at: str | None = None
    data_window: dict[str, Any] | None = None
    definition_count: int = 0

    @property
    def survives(self) -> bool:
        if self.verdict is not None:
            return self.verdict == "survives"
        return (
            self.verdict != "not_measured"
            and self.mean_atr is not None
            and self.z is not None
            and self.events >= MIN_EVENTS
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


def _session_bucket(stamp: datetime) -> str:
    """Map a UTC timestamp to the same four T-323 session buckets used for events."""
    minutes = stamp.hour * 60 + stamp.minute
    if minutes < 8 * 60:
        return "Asia"
    if minutes < 13 * 60 + 30:
        return "London"
    if minutes < 17 * 60:
        return "New York open"
    return "New York afternoon"


def _event_session(event: concepts.Event, candles: Sequence[Candle]) -> str:
    """Assign T-323 events to four UTC session buckets; legacy concepts stay in all."""
    if not (
        event.concept.startswith("reject_")
        or event.concept.startswith("ema_vwap_eq_cross_")
        or event.concept.startswith("price_")
        or event.concept.startswith("ema_cross_")
        or event.concept.startswith("rsi_")
        or event.concept.startswith("bollinger_")
        or event.concept.startswith("adx_")
        or event.concept.startswith("di_cross_")
    ):
        return "all"
    return _session_bucket(candles[event.index].ts_utc)


def _control_pool(
    candles: Sequence[Candle],
    valid: Sequence[int],
    session: str,
    horizon: int,
) -> list[int]:
    """Return valid control bars from the event's own session, never from other hours."""
    if session == "all":
        return [index for index in valid if index + horizon < len(candles)]
    return [
        index
        for index in valid
        if index + horizon < len(candles) and _session_bucket(candles[index].ts_utc) == session
    ]


def reactions(
    candles: Sequence[Candle],
    instrument: str,
    *,
    cost_points: float = 0.0,
    horizons: Sequence[int] = HORIZONS,
    draws: int = CONTROL_DRAWS,
    seed: int = 1,
    include_t323: bool = True,
    include_grid: bool = True,
) -> list[Reaction]:
    """Measure every concept and the T-323 indicator slice for one instrument's candles."""
    atrs = indicators.atr(candles, 14)
    rng = random.Random(seed)
    valid = [i for i in range(len(candles)) if atrs[i]]
    groups: dict[tuple[str, int, str], list[int]] = {}
    events = concepts.all_events(candles)
    if include_t323:
        events.extend(t323_events(candles, grid=include_grid))
    for event in events:
        session = _event_session(event, candles)
        groups.setdefault((event.concept, event.direction, session), []).append(event.index)
    found: list[Reaction] = []
    definition_count = len(groups) * len(horizons)
    tested_at = datetime.now(UTC).isoformat()
    data_window = {
        "candles": len(candles),
        "first_bar": candles[0].ts_utc.isoformat() if candles else None,
        "last_bar": candles[-1].ts_utc.isoformat() if candles else None,
    }
    for (concept, direction, session), indexes in sorted(groups.items()):
        for h in horizons:
            values = [
                (i, v)
                for i in indexes
                if (v := _moves(candles, atrs, i, direction, h, cost_points)) is not None
            ]
            if len(values) < MIN_EVENTS:
                # Keep the definition in the persisted table.  A missing row used to
                # make the study look as if it had never tested this concept/horizon,
                # and allowed downstream code to accidentally treat it as untested
                # rather than explicitly underpowered.
                found.append(
                    Reaction(
                        instrument=instrument,
                        concept=concept,
                        direction=direction,
                        horizon_bars=h,
                        events=len(values),
                        mean_atr=None,
                        hit_rate=None,
                        control_mean=None,
                        # A zero z-score keeps the legacy numeric report shape;
                        # ``verdict=not_measured`` is the authoritative marker.
                        z=0.0,
                        years_measured=0,
                        years_positive=0,
                        session=session,
                        verdict="not_measured",
                        tested_at=tested_at,
                        data_window=data_window,
                        definition_count=definition_count,
                    )
                )
                continue
            moves = [v for _, v in values]
            mean = sum(moves) / len(moves)
            pool = _control_pool(candles, valid, session, h)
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
            base = (
                len(moves) >= MIN_EVENTS
                and mean > 0
                and (mean - control) / spread >= MIN_Z
                and len(measured) >= MIN_YEARS_POSITIVE + 1
                and len(positive) >= MIN_YEARS_POSITIVE
            )
            adjusted = MIN_Z + math.sqrt(2 * math.log(max(1, definition_count)))
            verdict = (
                "survives"
                if base and (mean - control) / spread >= adjusted
                else "tentative"
                if base
                else "noise"
            )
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
                    verdict=verdict,
                    tested_at=tested_at,
                    data_window=data_window,
                    definition_count=definition_count,
                )
            )
    return found


def plain_trade_table(
    candles: Sequence[Candle],
    instrument: str,
    *,
    events: Sequence[concepts.Event] | None = None,
    cost_points: float = 0.0,
    horizon_bars: int = 36,
    target_rs: Sequence[float] = (1.0, 2.0),
) -> list[dict[str, Any]]:
    """Evaluate the plain next-open rejection trade by year, without look-ahead.

    Only T-323 rejection events are eligible. A stop hit wins the same-bar tie against a target,
    and an unhit trade is marked at the horizon close. This is a study report, not an order model.
    """
    selected = events if events is not None else t323_events(candles)
    stats: dict[tuple[str, int, str, float, int], dict[str, Any]] = {}
    for event in selected:
        if not event.concept.startswith("reject_") or event.direction not in (-1, 1):
            continue
        entry_index = event.index + 1
        if entry_index >= len(candles):
            continue
        entry = candles[entry_index].open
        signal = candles[event.index]
        risk = (entry - signal.low) if event.direction > 0 else (signal.high - entry)
        if risk <= 0:
            continue
        session = _event_session(event, candles)
        for target_r in target_rs:
            target = entry + event.direction * risk * target_r
            stop = signal.low if event.direction > 0 else signal.high
            exit_price = candles[min(len(candles) - 1, entry_index + horizon_bars)].close
            won = False
            for bar in candles[entry_index : min(len(candles), entry_index + horizon_bars + 1)]:
                if event.direction > 0:
                    if bar.low <= stop:
                        exit_price = stop
                        break
                    if bar.high >= target:
                        exit_price, won = target, True
                        break
                else:
                    if bar.high >= stop:
                        exit_price = stop
                        break
                    if bar.low <= target:
                        exit_price, won = target, True
                        break
            pnl = (exit_price - entry) * event.direction - cost_points
            key = (event.concept, event.direction, session, float(target_r), signal.ts_utc.year)
            row = stats.setdefault(
                key,
                {
                    "instrument": instrument,
                    "concept": event.concept,
                    "direction": event.direction,
                    "session": session,
                    "target_r": float(target_r),
                    "year": signal.ts_utc.year,
                    "trades": 0,
                    "wins": 0,
                    "gross_profit": 0.0,
                    "gross_loss": 0.0,
                    "net": 0.0,
                },
            )
            row["trades"] = int(row["trades"]) + 1
            row["wins"] = int(row["wins"]) + int(won)
            row["gross_profit"] = float(row["gross_profit"]) + max(0.0, pnl)
            row["gross_loss"] = float(row["gross_loss"]) + min(0.0, pnl)
            row["net"] = float(row["net"]) + pnl
    result: list[dict[str, Any]] = []
    for row in stats.values():
        gross_loss = abs(float(row["gross_loss"]))
        row["profit_factor"] = (
            round(float(row["gross_profit"]) / gross_loss, 4) if gross_loss else None
        )
        row["net"] = round(float(row["net"]), 4)
        row["gross_profit"] = round(float(row["gross_profit"]), 4)
        row["gross_loss"] = round(float(row["gross_loss"]), 4)
        result.append(row)
    return sorted(
        result,
        key=lambda row: (
            str(row["concept"]),
            int(row["direction"]),
            str(row["session"]),
            float(row["target_r"]),
            int(row["year"]),
        ),
    )


def summary(table: Sequence[Reaction], top: int = 8) -> dict[str, Any]:
    """What the idea step receives: the surviving reactions, best first, and how much was noise."""
    survivors = sorted((r for r in table if r.survives), key=lambda r: -(r.z or 0.0))
    measured = [r for r in table if r.verdict != "not_measured"]
    noise = [r for r in measured if r.verdict == "noise"]
    return {
        # Keep the historical field name as the total table size for report
        # compatibility; the explicit count below distinguishes underpowered rows.
        "measured": len(table),
        "measured_definitions": len(measured),
        "noise": len(noise),
        "not_measured": len(table) - len(measured),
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
