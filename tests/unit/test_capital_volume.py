from decimal import Decimal

import pytest

from trader.data.capital_volume import (
    ABSENT,
    MALFORMED,
    NEGATIVE,
    NON_INTEGRAL,
    VolumeRejectionMetric,
    validate_last_traded_volume,
)


@pytest.mark.parametrize(
    ("raw", "value", "reason"),
    [
        (42, 42, None),
        (0, 0, None),
        (2.0, 2, None),
        (Decimal("3"), 3, None),
        (None, None, ABSENT),
        (-1, -1, NEGATIVE),
        (2.5, None, NON_INTEGRAL),
        (Decimal("1.25"), None, NON_INTEGRAL),
        ("42", None, MALFORMED),
        (True, None, MALFORMED),
        (float("nan"), None, MALFORMED),
        (float("inf"), None, MALFORMED),
    ],
)
def test_validate_last_traded_volume(raw, value, reason):
    result = validate_last_traded_volume(raw)
    assert result.value == value
    assert result.reason == reason


def test_rejection_metric_counts_only_invalid_or_absent_values() -> None:
    metric = VolumeRejectionMetric()
    for raw in (10, 0, None, -1, 1.5, "bad", None):
        metric.observe(validate_last_traded_volume(raw))

    assert metric.total == 5
    assert metric.counts == {"absent": 2, "negative": 1, "non_integral": 1, "malformed": 1}
