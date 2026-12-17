from datetime import UTC, datetime, timedelta
from decimal import Decimal

from trader.experiments.t336_shadow import AlertTrade, ShadowTrade, daily_card, match_trades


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
