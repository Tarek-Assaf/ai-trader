from datetime import UTC, datetime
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
from trader.data.capital_volume_store import CapitalVolumeStore, VolumeBar


@pytest.mark.parametrize(
    ("raw", "value", "reason"),
    [
        (42, 42, None),
        (0, 0, None),
        (2.0, 2, None),
        (Decimal("3"), 3, None),
        (None, None, ABSENT),
        (-1, None, NEGATIVE),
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


def test_companion_store_is_idempotent_and_rest_overrides_websocket(tmp_path) -> None:
    store = CapitalVolumeStore(tmp_path)
    stamp = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
    ws = VolumeBar("US100", stamp, "MINUTE", 0, "capital_ws")
    rest = VolumeBar("US100", stamp, "MINUTE", 12, "capital_rest")

    assert store.upsert("NSXUSD", ws) is True
    assert store.upsert("NSXUSD", ws) is False
    assert store.upsert("NSXUSD", rest) is True
    assert store.upsert("NSXUSD", ws) is False

    import pyarrow.parquet as pq

    rows = pq.read_table(tmp_path / "NSXUSD/1m_capital_volume/2026/12.parquet").to_pylist()
    assert rows == [
        {
            "epic": "US100",
            "ts_utc": stamp,
            "resolution": "MINUTE",
            "last_traded_volume": 12,
            "source": "capital_rest",
            "lineage_tag": "capital_last_traded_volume_v1",
        }
    ]


def test_companion_store_keeps_null_and_rejects_duplicate_keys(tmp_path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    store = CapitalVolumeStore(tmp_path)
    stamp = datetime(2026, 12, 25, 5, 0, tzinfo=UTC)
    assert store.upsert("XAUUSD", VolumeBar("GOLD", stamp, "MINUTE", "bad", "capital_ws"))
    assert store.rejection_metric.counts == {"malformed": 1}
    path = tmp_path / "XAUUSD/1m_capital_volume/2026/12.parquet"
    rows = pq.read_table(path).to_pylist()
    pq.write_table(pa.Table.from_pylist(rows + rows), path)
    with pytest.raises(ValueError, match="duplicate volume key"):
        store.upsert("XAUUSD", VolumeBar("GOLD", stamp, "MINUTE", 1, "capital_ws"))


def test_trading_consumers_do_not_import_companion_dataset() -> None:
    root = __import__("pathlib").Path(__file__).parents[2] / "src/trader"
    for directory in (root / "execution", root / "risk", root / "lab", root / "experiments"):
        for path in directory.rglob("*.py"):
            assert "capital_volume_store" not in path.read_text(encoding="utf-8")
