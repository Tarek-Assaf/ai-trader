from datetime import UTC, datetime, timedelta
from decimal import Decimal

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
    assert daily_card(matches) == {
        "matched": 0,
        "alert_only": 1,
        "shadow_only": 0,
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


def test_shadow_simulator_and_runner_are_file_only(tmp_path) -> None:
    signal_at = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    bars = [
        ShadowBar(signal_at + timedelta(minutes=3), Decimal("101"), Decimal("106"), Decimal("102")),
        ShadowBar(signal_at + timedelta(minutes=6), Decimal("106"), Decimal("111"), Decimal("104")),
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
    output = tmp_path / "shadow.jsonl"
    run_shadow_book(
        [
            {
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
