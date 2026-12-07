from __future__ import annotations

from typing import Any

from trader.discovery.yearboard import (
    build_board,
    pick_tested,
    render_markdown,
    year_passes,
)


def _bucket(trades: int, pf: float, net: float) -> dict[str, Any]:
    return {"trades": trades, "pf": pf, "net": net}


def _tested() -> dict[str, Any]:
    spec = {"instrument": "XAUUSD", "timeframe_minutes": 5}
    return {
        "a": {"name": "London fade", "verdict": "rejected", "oos_pf": 1.2, "spec": spec},
        "b": {"name": "Trend break", "verdict": "rejected", "oos_pf": 1.0, "spec": spec},
        "c": {"name": "no spec", "verdict": "rejected", "oos_pf": 9.0},
    }


YEARS = {
    "a": {
        "2021": _bucket(80, 1.6, 40.0),
        "2022": _bucket(70, 1.1, 5.0),
        "2023": _bucket(90, 1.4, 30.0),
    },
    "b": {"2021": _bucket(10, 3.0, 20.0), "2022": _bucket(60, 1.5, -1.0)},
}


def _by_year(table: dict[str, Any]) -> Any:
    def lookup(spec: dict[str, Any]) -> dict[str, Any]:
        return table[spec["_key"]]

    return lookup


def _board() -> Any:
    tested = _tested()
    for key in ("a", "b"):
        tested[key]["spec"] = {**tested[key]["spec"], "_key": key}
    return build_board(tested, _by_year(YEARS))


def test_a_year_pass_needs_trades_profit_factor_and_a_positive_net() -> None:
    assert year_passes(_bucket(30, 1.3, 1.0))
    assert not year_passes(_bucket(29, 5.0, 10.0))
    assert not year_passes(_bucket(100, 1.29, 10.0))
    assert not year_passes(_bucket(100, 1.5, 0.0))


def test_the_board_lists_which_strategy_passed_each_year() -> None:
    board = _board()
    assert board.years() == ["2021", "2022", "2023"]
    assert [item.name for item, _row in board.passing_in("2021")] == ["London fade"]
    assert board.passing_in("2022") == []
    assert [item.name for item, _row in board.passing_in("2023")] == ["London fade"]
    fade = next(item for item in board.strategies if item.name == "London fade")
    assert fade.years_passed == 2


def test_strategies_without_a_spec_or_a_result_are_skipped() -> None:
    assert [key for key, _ in pick_tested(_tested(), None)] == ["a", "b"]

    def broken(_spec: dict[str, Any]) -> dict[str, Any]:
        raise KeyError("no candles")

    assert build_board(_tested(), broken).strategies == []


def test_the_markdown_names_each_year_and_says_it_is_not_gate_1() -> None:
    text = render_markdown(_board())
    assert "not Gate 1" in text
    assert "## 2023: 1 of 2 passed" in text
    assert "No strategy passed this year." in text
    assert "London fade" in text


def test_the_board_keeps_at_most_three_copies_of_one_idea() -> None:
    spec = {"instrument": "XAUUSD", "timeframe_minutes": 3}
    tested = {
        f"h{i}": {
            "name": "modified " * i + "XAU prior-day-low reclaim",
            "oos_pf": 1.0 + i / 100,
            "spec": spec,
        }
        for i in range(8)
    }
    tested["other"] = {
        "name": "NSX opening range",
        "oos_pf": 0.5,
        "spec": {**spec, "instrument": "NSXUSD"},
    }
    picked = [key for key, _ in pick_tested(tested, None)]
    assert len(picked) == 4 and "other" in picked


def test_a_year_with_no_pass_shows_the_closest_strategies() -> None:
    text = render_markdown(_board())
    assert "Closest:" in text
    assert "PF 1.10" in text


def test_the_board_stops_at_its_deadline_and_says_how_many_it_measured() -> None:
    ticks = iter(range(100))
    board = build_board(
        _tested_with_specs(),
        lambda _spec: {"2021": _bucket(80, 1.6, 40.0)},
        per_family=0,
        deadline=0.5,
        clock=lambda: next(ticks),
    )
    assert board.selected == 2 and len(board.strategies) == 1
    assert "Measured 1 of 2 selected strategies." in render_markdown(board)


def _tested_with_specs() -> dict[str, Any]:
    spec = {"instrument": "XAUUSD", "timeframe_minutes": 5}
    return {
        "a": {"name": "one", "oos_pf": 1.2, "spec": spec},
        "b": {"name": "two", "oos_pf": 1.1, "spec": spec},
    }


def test_command_line_defaults_cover_every_option_main_reads() -> None:
    from trader.discovery.yearboard import build_parser

    args = build_parser().parse_args([])
    assert args.limit == 0
    assert args.per_family == 3
    assert args.max_minutes == 90.0
    assert args.out is None
    assert build_parser().parse_args(["--per-family", "0"]).per_family == 0
