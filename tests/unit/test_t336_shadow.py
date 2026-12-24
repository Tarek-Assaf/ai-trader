import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from inspect import signature
from zoneinfo import ZoneInfo

import trader.experiments.t336_shadow as shadow_module
from trader.data.market_hours import MarketHours
from trader.experiments.t336_shadow import (
    CAUSES,
    AlertTrade,
    ShadowBar,
    ShadowTrade,
    TradeMatch,
    classify_cause,
    daily_card,
    match_trades,
    run_shadow_book,
    simulate_shadow_trade,
)


def _shadow(trade_id: str, at: datetime) -> ShadowTrade:
    return ShadowTrade(
        trade_id=trade_id,
        epic="US100",
        direction="BUY",
        opened_at=at,
        entry=Decimal("100"),
        stop=Decimal("95"),
        targets=(Decimal("105"), Decimal("110"), Decimal("115")),
    )


def _alert(trade_id: str, at: datetime) -> AlertTrade:
    return AlertTrade(
        trade_id=trade_id,
        epic="US100",
        direction="BUY",
        opened_at=at,
        entry=Decimal("100.2"),
        stop=Decimal("95"),
        targets=(Decimal("105"), Decimal("110"), Decimal("115")),
    )


def test_matcher_consumes_nearest_trade_and_keeps_unmatched_rows() -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    matches = match_trades(
        [_shadow("s1", start), _shadow("s2", start + timedelta(minutes=12))],
        [_alert("a1", start + timedelta(seconds=30))],
    )
    assert [(row.kind, row.shadow_id, row.alert_id) for row in matches] == [
        ("matched", "s1", "a1"),
        ("shadow_only", "s2", None),
    ]
    assert matches[0].entry_difference == Decimal("0.2")


def test_matcher_reports_alert_only_and_daily_card(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    matches = match_trades([], [_alert("a1", start)])
    assert matches[0].kind == "alert_only"
    assert matches[0].cause == "other"
    assert matches[0].unmatched_reason == "no_shadow_within_bar"
    assert daily_card(matches) == {
        "matched": 0,
        "alert_only": 1,
        "shadow_only": 0,
        "data_gap": 0,
        "match_rate": 0.0,
    }


def test_matcher_uses_global_smallest_gap() -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    matches = match_trades(
        [_shadow("s1", start + timedelta(minutes=150))],
        [
            _alert("a0", start),
            _alert("a25", start + timedelta(minutes=150)),
        ],
        bar_window=timedelta(minutes=180),
    )
    assert [(row.kind, row.alert_id) for row in matches] == [
        ("matched", "a25"),
        ("alert_only", "a0"),
    ]


def test_matcher_deduplicates_account_copies_by_alert_id() -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    a01 = AlertTrade(
        trade_id="deal-01",
        epic="US100",
        direction="BUY",
        opened_at=start,
        entry=Decimal("100.2"),
        stop=Decimal("95"),
        targets=(Decimal("105"), Decimal("110"), Decimal("115")),
        alert_id="tv-1",
        account="01",
    )
    a02 = AlertTrade(
        trade_id="deal-02",
        epic="US100",
        direction="BUY",
        opened_at=start,
        entry=Decimal("100.2"),
        stop=Decimal("95"),
        targets=(Decimal("105"), Decimal("110"), Decimal("115")),
        alert_id="tv-1",
        account="02",
    )
    matches = match_trades([_shadow("s1", start)], [a01, a02])
    assert [row.kind for row in matches] == ["matched"]


def test_daily_card_rate_includes_shadow_only() -> None:
    rows = [
        ("matched", "s1", "a1"),
        ("alert_only", None, "a2"),
        ("shadow_only", "s2", None),
    ]
    matches = tuple(TradeMatch(kind, shadow_id, alert_id) for kind, shadow_id, alert_id in rows)
    assert daily_card(matches)["match_rate"] == 1 / 3


def test_cause_is_from_fixed_spec_list() -> None:
    assert classify_cause(entry_difference=Decimal("0"), stop_difference=Decimal("1")) in CAUSES
    assert "structure_stop" not in CAUSES


def test_daily_card_registers_research_candidate_without_execution(tmp_path) -> None:
    path = tmp_path / "daily.md"
    shadow_module.write_daily_card(path, [])
    text = path.read_text(encoding="utf-8")
    assert "ema9_vwap_volume_short: blocked" in text
    assert "no validated stop/exit" in text


def test_shadow_simulator_and_runner_are_file_only(tmp_path) -> None:
    signal_at = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    bars = [
        ShadowBar(
            signal_at, Decimal("101"), Decimal("106"), Decimal("99"), tick_size=Decimal("0.1")
        ),
        ShadowBar(signal_at + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("104")),
        ShadowBar(signal_at + timedelta(minutes=9), Decimal("111"), Decimal("116"), Decimal("109")),
    ]
    simulation = simulate_shadow_trade(
        direction="BUY",
        signal_at=signal_at,
        stop=Decimal("95"),
        targets=(Decimal("105"), Decimal("110"), Decimal("115")),
        size=Decimal("1"),
        bars=bars,
    )
    assert simulation.entry == Decimal("101")
    assert [leg.size for leg in simulation.legs] == [
        Decimal("0.4"),
        Decimal("0.3"),
        Decimal("0.3"),
    ]
    assert [leg.exit_reason for leg in simulation.legs] == ["tp1", "tp2", "tp3"]
    assert simulation.legs[1].exited_at == signal_at + timedelta(minutes=3)
    output = tmp_path / "shadow.jsonl"
    run_shadow_book(
        [
            {
                "signal_id": "sig-1",
                "epic": "US100",
                "direction": "BUY",
                "signal_at": signal_at,
                "stop": Decimal("95"),
                "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
                "size": Decimal("1"),
            }
        ],
        {"US100": bars},
        output,
    )
    assert output.read_text(encoding="utf-8").count("\n") == 1
    run_shadow_book(
        [
            {
                "signal_id": "sig-1",
                "epic": "US100",
                "direction": "BUY",
                "signal_at": signal_at,
                "stop": Decimal("95"),
                "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
                "size": Decimal("1"),
            }
        ],
        {"US100": bars},
        output,
    )
    assert output.read_text(encoding="utf-8").count("\n") == 1


def test_pending_signal_preserves_prior_rows(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    output = tmp_path / "shadow.jsonl"
    signal = {
        "signal_id": "sig-pending",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    run_shadow_book([signal], {"US100": []}, output)
    run_shadow_book(
        [
            {
                **signal,
                "signal_id": "sig-complete",
            }
        ],
        {
            "US100": [
                ShadowBar(
                    start,
                    Decimal("101"),
                    Decimal("106"),
                    Decimal("100"),
                )
            ]
        },
        output,
    )
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert [row["signal_id"] for row in rows] == ["sig-pending", "sig-complete"]
    assert rows[0]["status"] == "pending"


def test_no_gateway_handle_in_shadow_interfaces() -> None:
    assert "gateway" not in signature(run_shadow_book).parameters
    assert "gateway" not in signature(simulate_shadow_trade).parameters
    assert not any("gateway" in name.lower() for name in vars(shadow_module))


def test_runner_preserves_filled_row_when_bars_roll_forward(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-stable",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "stable.jsonl"
    run_shadow_book(
        [signal],
        {"US100": [ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100"))]},
        output,
    )
    first = json.loads(output.read_text(encoding="utf-8"))
    run_shadow_book(
        [signal],
        {
            "US100": [
                ShadowBar(
                    start + timedelta(hours=5),
                    Decimal("120"),
                    Decimal("121"),
                    Decimal("119"),
                )
            ]
        },
        output,
    )
    second = json.loads(output.read_text(encoding="utf-8"))
    assert second["entry"] == first["entry"] == "101"
    assert second["entry_bar_at"] == first["entry_bar_at"]


def test_runner_keeps_complete_row_immutable_when_bars_roll_forward(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-complete-stable",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "complete-stable.jsonl"
    initial_bars = [
        ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100")),
        ShadowBar(start + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("104")),
        ShadowBar(start + timedelta(minutes=6), Decimal("111"), Decimal("116"), Decimal("109")),
    ]
    run_shadow_book([signal], {"US100": initial_bars}, output)
    first = json.loads(output.read_text(encoding="utf-8"))
    assert first["status"] == "complete"
    run_shadow_book(
        [signal],
        {
            "US100": [
                *initial_bars,
                ShadowBar(start + timedelta(hours=5), Decimal("90"), Decimal("91"), Decimal("89")),
            ]
        },
        output,
    )
    second = json.loads(output.read_text(encoding="utf-8"))
    assert second == first


def test_runner_advances_valid_prefix_before_later_gap(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-gap",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "gap.jsonl"
    first_bar = ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first_bar]}, output)
    first = json.loads(output.read_text(encoding="utf-8"))
    assert first["status"] == "open"
    run_shadow_book(
        [signal],
        {
            "US100": [
                first_bar,
                ShadowBar(
                    start + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("104")
                ),
                ShadowBar(
                    start + timedelta(minutes=12), Decimal("90"), Decimal("91"), Decimal("89")
                ),
            ]
        },
        output,
    )
    second = json.loads(output.read_text(encoding="utf-8"))
    assert second["status"] == "open"
    assert second["reason"] == "bar_gap"
    assert [leg["reason"] for leg in second["legs"]] == ["tp1", "tp2"]
    assert second["last_bar_at"] == (start + timedelta(minutes=3)).isoformat()


def test_runner_closes_unfilled_gap_after_bounded_wait(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-data-gap",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "data-gap.jsonl"
    first_bar = ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first_bar]}, output)
    run_shadow_book(
        [signal],
        {
            "US100": [
                first_bar,
                ShadowBar(
                    start + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("104")
                ),
                ShadowBar(
                    start + timedelta(minutes=21), Decimal("111"), Decimal("111"), Decimal("109")
                ),
            ]
        },
        output,
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "data_gap"
    assert row["reason"] == "data_gap"
    assert row["data_gap_at"] == (start + timedelta(minutes=21)).isoformat()
    run_shadow_book(
        [signal],
        {
            "US100": [
                first_bar,
                ShadowBar(
                    start + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("104")
                ),
            ]
        },
        output,
    )
    assert json.loads(output.read_text(encoding="utf-8")) == row


def test_runner_restarts_gap_clock_when_new_gap_appears(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-gap-clock",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "gap-clock.jsonl"
    first_bar = ShadowBar(start, Decimal("101"), Decimal("104"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first_bar]}, output)
    first_gap = ShadowBar(
        start + timedelta(minutes=6), Decimal("101"), Decimal("104"), Decimal("100")
    )
    run_shadow_book([signal], {"US100": [first_bar, first_gap]}, output)
    middle = [
        ShadowBar(start + timedelta(minutes=offset), Decimal("101"), Decimal("104"), Decimal("100"))
        for offset in (3, 6, 9, 12, 15, 18)
    ]
    second_gap = ShadowBar(
        start + timedelta(minutes=24), Decimal("101"), Decimal("104"), Decimal("100")
    )
    run_shadow_book([signal], {"US100": [first_bar, *middle, second_gap]}, output)
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "open"
    assert row["reason"] == "bar_gap"
    assert row["gap_since"] == (start + timedelta(minutes=21)).isoformat()


def test_runner_closes_entry_bar_missing_after_bounded_wait(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-entry-gap",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "entry-gap.jsonl"
    first = ShadowBar(start + timedelta(minutes=9), Decimal("101"), Decimal("104"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first]}, output)
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "pending"
    assert row["reason"] == "entry_bar_missing"
    later = ShadowBar(start + timedelta(minutes=18), Decimal("101"), Decimal("104"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first, later]}, output)
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "data_gap"
    assert row["reason"] == "data_gap"


def test_runner_marks_scheduled_close_without_feed_fault(tmp_path) -> None:
    start = datetime(2026, 12, 17, 4, 57, tzinfo=UTC)
    signal = {
        "signal_id": "sig-market-close",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    schedule = MarketHours(
        zone=ZoneInfo("UTC"),
        weekly={day: ((0, 300), (360, 1440)) for day in range(5)} | {5: (), 6: ()},
    )
    output = tmp_path / "market-close.jsonl"
    first = ShadowBar(start + timedelta(minutes=9), Decimal("101"), Decimal("104"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first]}, output, market_hours_by_epic={"US100": schedule})
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "pending"
    assert row["reason"] == "market_closed"
    later = ShadowBar(
        start + timedelta(hours=1, minutes=9), Decimal("101"), Decimal("104"), Decimal("100")
    )
    run_shadow_book(
        [signal],
        {"US100": [first, later]},
        output,
        market_hours_by_epic={"US100": schedule},
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "pending"
    assert row["reason"] == "market_closed"


def test_runner_data_gap_wait_counts_open_time_only(tmp_path) -> None:
    start = datetime(2026, 12, 17, 4, 57, tzinfo=UTC)
    signal = {
        "signal_id": "sig-session-gap",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    schedule = MarketHours(
        zone=ZoneInfo("UTC"),
        weekly={day: ((0, 300), (360, 1440)) for day in range(5)} | {5: (), 6: ()},
    )
    output = tmp_path / "session-gap.jsonl"
    first = ShadowBar(start, Decimal("101"), Decimal("104"), Decimal("100"))
    run_shadow_book([signal], {"US100": [first]}, output, market_hours_by_epic={"US100": schedule})
    later = ShadowBar(
        start + timedelta(hours=1, minutes=15), Decimal("101"), Decimal("104"), Decimal("100")
    )
    run_shadow_book(
        [signal],
        {"US100": [first, later]},
        output,
        market_hours_by_epic={"US100": schedule},
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "open"
    assert row["reason"] == "bar_gap"
    latest = ShadowBar(
        start + timedelta(hours=1, minutes=18), Decimal("101"), Decimal("104"), Decimal("100")
    )
    run_shadow_book(
        [signal],
        {"US100": [first, later, latest]},
        output,
        market_hours_by_epic={"US100": schedule},
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "data_gap"
    assert row["data_gap_at"] == latest.opened_at.isoformat()


def test_daily_card_counts_data_gaps_outside_match_rate() -> None:
    matches = (
        TradeMatch("matched", "s1", "a1"),
        TradeMatch("data_gap", "s2", None, cause="other"),
    )
    assert daily_card(matches) == {
        "matched": 1,
        "alert_only": 0,
        "shadow_only": 0,
        "data_gap": 1,
        "match_rate": 1.0,
    }


def test_runner_detects_gap_on_initial_window(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-initial-gap",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "initial-gap.jsonl"
    run_shadow_book(
        [signal],
        {
            "US100": [
                ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100")),
                ShadowBar(
                    start + timedelta(minutes=9), Decimal("100"), Decimal("100"), Decimal("90")
                ),
            ]
        },
        output,
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "open"
    assert row["reason"] == "bar_gap"
    assert row["total_pnl"] == "1.6"


def test_runner_resumes_without_entry_bar_and_preserves_tick_size(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-resume",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "resume.jsonl"
    first_bar = ShadowBar(
        start,
        Decimal("101"),
        Decimal("106"),
        Decimal("100"),
        tick_size=Decimal("0.5"),
    )
    run_shadow_book([signal], {"US100": [first_bar]}, output)
    first = json.loads(output.read_text(encoding="utf-8"))
    assert first["tick_size"] == "0.5"
    run_shadow_book(
        [signal],
        {
            "US100": [
                ShadowBar(
                    start + timedelta(minutes=3), Decimal("106"), Decimal("111"), Decimal("100.6")
                ),
                ShadowBar(
                    start + timedelta(minutes=6), Decimal("111"), Decimal("116"), Decimal("109")
                ),
            ]
        },
        output,
    )
    second = json.loads(output.read_text(encoding="utf-8"))
    assert second["status"] == "complete"
    assert second["legs"][-1]["reason"] == "tp3"


def test_market_calendar_closure_is_not_a_bar_gap(tmp_path) -> None:
    start = datetime(2026, 12, 17, 6, 57, tzinfo=UTC)
    signal = {
        "signal_id": "sig-break",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    schedule = MarketHours(
        zone=ZoneInfo("UTC"),
        weekly={day: ((0, 420), (480, 1440)) for day in range(5)} | {5: (), 6: ()},
    )
    output = tmp_path / "break.jsonl"
    run_shadow_book(
        [signal],
        {
            "US100": [
                ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100")),
                ShadowBar(
                    start + timedelta(hours=1, minutes=3),
                    Decimal("106"),
                    Decimal("111"),
                    Decimal("104"),
                ),
            ]
        },
        output,
        market_hours_by_epic={"US100": schedule},
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "open"
    assert "reason" not in row


def test_runner_reports_open_legs_until_all_targets_exit(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-open",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "open.jsonl"
    run_shadow_book(
        [signal],
        {"US100": [ShadowBar(start, Decimal("101"), Decimal("106"), Decimal("100"))]},
        output,
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "open"
    assert row["open_legs"] == [2, 3]


def test_runner_marks_distant_first_bar_pending(tmp_path) -> None:
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    signal = {
        "signal_id": "sig-distant",
        "epic": "US100",
        "direction": "BUY",
        "signal_at": start,
        "stop": Decimal("95"),
        "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
        "size": Decimal("1"),
    }
    output = tmp_path / "distant.jsonl"
    run_shadow_book(
        [signal],
        {
            "US100": [
                ShadowBar(
                    start + timedelta(minutes=9),
                    Decimal("101"),
                    Decimal("106"),
                    Decimal("100"),
                )
            ]
        },
        output,
    )
    row = json.loads(output.read_text(encoding="utf-8"))
    assert row["status"] == "pending"
    assert row["reason"] == "entry_bar_missing"


def test_shadow_row_round_trips_htf_snapshot_by_cycle_and_alert_id(tmp_path) -> None:
    signal_at = datetime(2026, 12, 24, 7, 0, tzinfo=UTC)
    snapshot = {
        "timeframe": "15",
        "bar_open_time": "2026-12-24T06:45:00+00:00",
        "bar_closed": False,
        "bar_state": "forming",
        "ha_open": "100",
        "ha_close": "101",
        "ema_value": "99.5",
        "ema_period": 9,
        "refresh_ready": True,
        "source": "alert_payload",
        "captured_at": "2026-12-24T07:00:00+00:00",
        "missing_fields": [],
    }
    output = tmp_path / "shadow.jsonl"
    run_shadow_book(
        [
            {
                "signal_id": "sig-htf-1",
                "cycle_id": "cycle-htf-1",
                "alert_id": "alert-htf-1",
                "epic": "US100",
                "direction": "BUY",
                "signal_at": signal_at,
                "stop": Decimal("95"),
                "targets": (Decimal("105"), Decimal("110"), Decimal("115")),
                "size": Decimal("1"),
                "htf_snapshot": snapshot,
            }
        ],
        {
            "US100": [
                ShadowBar(signal_at, Decimal("100"), Decimal("106"), Decimal("99")),
                ShadowBar(
                    signal_at + timedelta(minutes=3),
                    Decimal("106"),
                    Decimal("111"),
                    Decimal("104"),
                ),
            ]
        },
        output,
    )
    row = json.loads(output.read_text(encoding="utf-8").strip())
    assert row["cycle_id"] == "cycle-htf-1"
    assert row["alert_id"] == "alert-htf-1"
    assert row["htf_snapshot"] == snapshot
