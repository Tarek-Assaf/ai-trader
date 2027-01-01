from datetime import UTC, datetime
from decimal import Decimal

from trader.experiments.t336_shadow import ShadowBar, forward_shadow_filter_flags


def test_t430_forward_flag_is_shadow_only() -> None:
    signal_at = datetime(2026, 1, 2, 15, 6, tzinfo=UTC)
    bars = [
        ShadowBar(
            datetime(2026, 1, 1, 15, 0, tzinfo=UTC),
            Decimal("100"),
            Decimal("101"),
            Decimal("99"),
            close=Decimal("100"),
        ),
        ShadowBar(
            datetime(2026, 1, 2, 14, 0, tzinfo=UTC),
            Decimal("99"),
            Decimal("100"),
            Decimal("98"),
            close=Decimal("99"),
        ),
        ShadowBar(
            datetime(2026, 1, 2, 14, 30, tzinfo=UTC),
            Decimal("99"),
            Decimal("100"),
            Decimal("98"),
            close=Decimal("99"),
        ),
        ShadowBar(
            datetime(2026, 1, 2, 14, 33, tzinfo=UTC),
            Decimal("98"),
            Decimal("99"),
            Decimal("97"),
            close=Decimal("98"),
        ),
        ShadowBar(
            datetime(2026, 1, 2, 14, 36, tzinfo=UTC),
            Decimal("97"),
            Decimal("98"),
            Decimal("96"),
            close=Decimal("96"),
        ),
        ShadowBar(
            datetime(2026, 1, 2, 15, 0, tzinfo=UTC),
            Decimal("96"),
            Decimal("96"),
            Decimal("94"),
            close=Decimal("95"),
        ),
        # Opens at signal_at, so it is not closed yet and must be ignored.
        ShadowBar(
            datetime(2026, 1, 2, 15, 6, tzinfo=UTC),
            Decimal("200"),
            Decimal("201"),
            Decimal("199"),
            close=Decimal("200"),
        ),
    ]
    flags = forward_shadow_filter_flags(bars, signal_at)
    assert flags == {
        "name": "t430_opening_range_below_exclude_overnight_up",
        "opening_range_position": "below",
        "overnight_gap": "down",
        "eligible": True,
        "mode": "shadow_only",
    }
