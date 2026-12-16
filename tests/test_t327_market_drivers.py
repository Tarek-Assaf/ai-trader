from datetime import UTC, date, datetime, timedelta

import pyarrow as pa
import pyarrow.parquet as pq
from scripts.research import t327_market_drivers as module

from trader.data.resample import Candle


def _candles(days: int = 14) -> list[Candle]:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    return [
        Candle(start + timedelta(days=i), 100 + i, 101 + i, 99 + i, 100 + i) for i in range(days)
    ]


def _fred(root, name: str, rows: list[tuple[date, float]]) -> None:
    pq.write_table(
        pa.Table.from_pylist([{"date": day, "value": value} for day, value in rows]),
        root / f"{name}.parquet",
    )


def test_publication_lag_skips_weekends_and_delays_dollar_index() -> None:
    assert module.publication_date(date(2024, 1, 5), "DFF") == date(2024, 1, 9)
    assert module.publication_date(date(2024, 1, 5), "DTWEXBGS") == date(2024, 1, 13)


def test_asof_join_does_not_use_unpublished_value(tmp_path) -> None:
    _fred(tmp_path, "DFF", [(date(2024, 1, 1), 1.0)])
    values, _ = module._asof_values(_candles(10), module.load_daily_series(tmp_path))
    # Jan 1 + two business days = Jan 3; Jan 2 remains unavailable.
    assert values["fred_DFF"][0] is None
    assert values["fred_DFF"][2] == 1.0


def test_missing_series_is_handled_and_lookahead_check_passes(tmp_path) -> None:
    _fred(tmp_path, "DGS10", [(date(2024, 1, 1), 4.0)])
    candles = _candles(10)
    loaded = module.load_daily_series(tmp_path)
    values, counts = module._asof_values(candles, loaded)
    assert counts["DFF"] == 0
    assert all(value is None for value in values["fred_DFF"])
    assert module.no_lookahead_daily_test(candles, tmp_path)["passed"]


def test_planted_daily_driver_beats_random_feature() -> None:
    result = module.planted_daily_effect_test()
    assert result["passed"]
    assert result["planted_score"] > result["random_score"]
