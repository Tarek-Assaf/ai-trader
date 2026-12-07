"""Year by year board: which tested strategy was profitable in which calendar year.

A *year pass* is a descriptive, in-sample check and is not Gate 1: in that year the strategy
made at least ``MIN_YEAR_TRADES`` trades, a profit factor of at least ``MIN_YEAR_PF`` after the
lab's pessimistic costs, and a positive net result.  The sealed holdout is never read.  Run it
inside the container::

    python -m trader.discovery.yearboard --limit 40 --out /workspace/state/discovery/yearboard.md

It only reads the discovery memory, the recorded candles and the lab configuration.
"""

from __future__ import annotations

import argparse
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MIN_YEAR_TRADES = 30  # same floor the bench uses to call a bucket reliable
MIN_YEAR_PF = 1.3  # the Gate 1 out-of-sample profit factor, applied to one year


@dataclass(frozen=True)
class YearRow:
    year: str
    trades: int
    pf: float
    net: float
    passed: bool


@dataclass(frozen=True)
class StrategyYears:
    spec_hash: str
    name: str
    instrument: str
    timeframe: int
    verdict: str
    rows: tuple[YearRow, ...]

    @property
    def years_passed(self) -> int:
        return sum(1 for row in self.rows if row.passed)


@dataclass
class Board:
    strategies: list[StrategyYears] = field(default_factory=list)
    selected: int = 0

    def years(self) -> list[str]:
        return sorted({row.year for item in self.strategies for row in item.rows})

    def passing_in(self, year: str) -> list[tuple[StrategyYears, YearRow]]:
        found = [
            (item, row)
            for item in self.strategies
            for row in item.rows
            if row.year == year and row.passed
        ]
        return sorted(found, key=lambda pair: pair[1].pf, reverse=True)


def year_passes(bucket: Mapping[str, Any]) -> bool:
    trades = int(bucket.get("trades") or 0)
    return (
        trades >= MIN_YEAR_TRADES
        and float(bucket.get("pf") or 0.0) >= MIN_YEAR_PF
        and float(bucket.get("net") or 0.0) > 0.0
    )


def strategy_years(
    spec_hash: str, entry: Mapping[str, Any], by_year: Mapping[str, Any]
) -> StrategyYears:
    spec = entry.get("spec") or {}
    rows = tuple(
        YearRow(
            year=str(year),
            trades=int(bucket.get("trades") or 0),
            pf=float(bucket.get("pf") or 0.0),
            net=float(bucket.get("net") or 0.0),
            passed=year_passes(bucket),
        )
        for year, bucket in sorted(by_year.items())
        if isinstance(bucket, Mapping)
    )
    return StrategyYears(
        spec_hash=spec_hash,
        name=str(entry.get("name") or spec_hash[:8]),
        instrument=str(spec.get("instrument") or "?"),
        timeframe=int(spec.get("timeframe_minutes") or 0),
        verdict=str(entry.get("verdict") or "?"),
        rows=rows,
    )


def family(name: str) -> str:
    """The idea behind a name: mutation and refinement prefixes are stripped."""
    words = [w for w in str(name).split() if w.lower() not in {"modified", "refined"}]
    return " ".join(words)[:40].lower() or str(name).lower()


def pick_tested(
    tested: Mapping[str, Any], limit: int | None, per_family: int = 3
) -> list[tuple[str, Mapping[str, Any]]]:
    """Strategies with a spec, best recorded out-of-sample profit factor first.

    At most ``per_family`` per idea, so forty near-copies of one idea cannot fill the board.
    """
    usable = [
        (key, value)
        for key, value in tested.items()
        if isinstance(value, Mapping) and value.get("spec")
    ]
    usable.sort(key=lambda item: float(item[1].get("oos_pf") or 0.0), reverse=True)
    seen: dict[tuple[str, str, int], int] = {}
    chosen: list[tuple[str, Mapping[str, Any]]] = []
    for key, value in usable:
        spec = value.get("spec") or {}
        slot = (
            family(str(value.get("name"))),
            str(spec.get("instrument")),
            int(spec.get("timeframe_minutes") or 0),
        )
        if per_family and seen.get(slot, 0) >= per_family:
            continue
        seen[slot] = seen.get(slot, 0) + 1
        chosen.append((key, value))
    return chosen if limit is None else chosen[:limit]


def build_board(
    tested: Mapping[str, Any],
    by_year_of: Any,
    *,
    limit: int | None = 40,
    per_family: int = 3,
    deadline: float | None = None,
    clock: Any = None,
) -> Board:
    """``by_year_of(spec) -> {year: bucket}``; a strategy whose run fails is left out.

    ``per_family=0`` keeps every copy of an idea; ``deadline`` (on ``clock``) stops measuring and
    records how many strategies were measured out of how many were selected.
    """
    board = Board()
    picked = pick_tested(tested, limit, per_family)
    board.selected = len(picked)
    for spec_hash, entry in picked:
        if deadline is not None and clock is not None and clock() > deadline:
            break
        try:
            by_year = by_year_of(entry["spec"])
        except Exception:  # noqa: BLE001 - one unusable spec must not stop the board
            continue
        if isinstance(by_year, Mapping) and "error" not in by_year:
            board.strategies.append(strategy_years(spec_hash, entry, by_year))
    return board


def render_markdown(board: Board) -> str:
    lines = [
        "# Year by year board",
        "",
        f"A year pass means at least {MIN_YEAR_TRADES} trades, profit factor of at least "
        f"{MIN_YEAR_PF} after costs and a positive net result in that calendar year. "
        "It is an in-sample description, not Gate 1 and not a promise of future results.",
        "",
        f"Measured {len(board.strategies)} of {board.selected} selected strategies.",
        "",
    ]
    if not board.strategies:
        return "\n".join(lines + ["No strategy could be measured."]) + "\n"
    for year in reversed(board.years()):
        passing = board.passing_in(year)
        lines.append(f"## {year}: {len(passing)} of {len(board.strategies)} passed")
        if not passing:
            lines += ["", "No strategy passed this year.", *_closest(board, year), ""]
            continue
        lines += [
            "",
            "| Strategy | Market | TF | Trades | PF | Net | Years passed |",
            "|---|---|---|---|---|---|---|",
        ]
        for item, row in passing:
            lines.append(
                f"| {item.name} | {item.instrument} | {item.timeframe}m | {row.trades} | "
                f"{row.pf:.2f} | {row.net:.1f} | {item.years_passed} of {len(item.rows)} |"
            )
        lines.append("")
    steady = sorted(
        board.strategies, key=lambda item: (item.years_passed, len(item.rows)), reverse=True
    )
    lines += [
        "## Most consistent strategies",
        "",
        "| Strategy | Market | TF | Years passed | Lab verdict |",
        "|---|---|---|---|---|",
    ]
    for item in steady[:10]:
        lines.append(
            f"| {item.name} | {item.instrument} | {item.timeframe}m | "
            f"{item.years_passed} of {len(item.rows)} | {item.verdict} |"
        )
    return "\n".join(lines) + "\n"


def _closest(board: Board, year: str, count: int = 3) -> list[str]:
    """The strategies nearest to a pass in a year, so a zero is not a blank."""
    rows = [(item, row) for item in board.strategies for row in item.rows if row.year == year]
    rows.sort(key=lambda pair: (pair[1].trades >= MIN_YEAR_TRADES, pair[1].pf), reverse=True)
    out = ["", "Closest:"]
    for item, row in rows[:count]:
        out.append(
            f"- {item.name[:60]} ({item.instrument} {item.timeframe}m): "
            f"{row.trades} trades, PF {row.pf:.2f}, net {row.net:.1f}"
        )
    return out if len(out) > 2 else []


def to_json(board: Board) -> str:
    return json.dumps(
        [
            {
                "spec_hash": item.spec_hash,
                "name": item.name,
                "instrument": item.instrument,
                "timeframe": item.timeframe,
                "verdict": item.verdict,
                "years": {
                    row.year: {
                        "trades": row.trades,
                        "pf": row.pf,
                        "net": row.net,
                        "passed": row.passed,
                    }
                    for row in item.rows
                },
            }
            for item in board.strategies
        ],
        indent=1,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limit", type=int, default=0, help="most strategies to measure; 0 for all"
    )
    parser.add_argument(
        "--per-family",
        type=int,
        default=3,
        help="most copies of one idea to measure; 0 keeps every copy",
    )
    parser.add_argument(
        "--max-minutes",
        type=float,
        default=90.0,
        help="stop measuring after this many minutes and report what was measured",
    )
    parser.add_argument(
        "--out", type=Path, default=None, help="write markdown here (and .json beside it)"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    from trader.discovery.memory import DiscoveryMemory
    from trader.discovery.mission import state_dir
    from trader.discovery.study import ANALYSES  # noqa: F401  (documents that by_year exists)
    from trader.workers.discovery import build_bench

    root = Path(__file__).resolve().parents[3]
    bench = build_bench(
        root / "config" / "strategy_lab.yaml",
        Path(os.environ.get("LAB_LAKE", "/workspace/data/lake")),
        Path(os.environ.get("LAB_HOLDOUT", "/workspace/data/holdout")),
    )
    memory = DiscoveryMemory(state_dir() / "memory.json")

    from trader.discovery.models import Candidate

    def by_year_of(spec: dict[str, Any]) -> Mapping[str, Any]:
        candidate = Candidate(
            spec_hash="yearboard",
            spec=spec,
            instrument=str(spec.get("instrument")),
            timeframe_minutes=int(spec.get("timeframe_minutes") or 0),
            origin="mutation",
            name="yearboard",
        )
        result: Mapping[str, Any] = bench.run(candidate, ["by_year"])["by_year"]
        return result

    import time

    board = build_board(
        memory.data["tested"],
        by_year_of,
        limit=args.limit or None,
        per_family=args.per_family,
        deadline=time.monotonic() + args.max_minutes * 60.0,
        clock=time.monotonic,
    )
    text = render_markdown(board)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        args.out.with_suffix(".json").write_text(to_json(board), encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
