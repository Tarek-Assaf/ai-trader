from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from trader.data.lake_health import inspect_lake


def _write(path: Path, rows: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.table(
            {
                "ts_utc": [datetime(2026, 1, 1, tzinfo=UTC)] * rows,
                "value": list(range(rows)),
            }
        ),
        path,
    )


def test_metadata_health_reports_latest_and_gaps_without_reading_rows(tmp_path: Path) -> None:
    _write(tmp_path / "alpaca/NSXUSD/1m/2024/01.parquet", 2)
    _write(tmp_path / "alpaca/NSXUSD/1m/2024/03.parquet", 3)
    _write(tmp_path / "alpaca/XAUUSD/1m/2024/01.parquet", 4)
    _write(tmp_path / "alpaca/XAUUSD/1m/2024/02.parquet", 5)
    _write(tmp_path / "fred/DFF.parquet", 6)

    report = inspect_lake(tmp_path)
    nsx = next(item for item in report["datasets"] if item["dataset"] == "alpaca/NSXUSD/1m")
    xau = next(item for item in report["datasets"] if item["dataset"] == "alpaca/XAUUSD/1m")
    assert report["read_only"] is True
    assert report["status"] == "degraded"
    assert nsx["rows"] == 5 and nsx["latest_month"] == "2024-03"
    assert nsx["missing_months"] == ["2024-02"]
    assert xau["status"] == "healthy" and xau["rows"] == 9


def test_missing_expected_dataset_is_explicit(tmp_path: Path) -> None:
    report = inspect_lake(tmp_path)
    assert report["status"] == "degraded"
    assert all(item["files"] == 0 for item in report["datasets"])


def test_absent_lake_is_not_provisioned(tmp_path: Path) -> None:
    lake = tmp_path / "not-created"
    report = inspect_lake(lake)
    assert report["status"] == "not_provisioned"
    assert all(item["status"] == "not_provisioned" for item in report["datasets"])


def test_zero_byte_parquet_is_degraded_without_crashing(tmp_path: Path) -> None:
    path = tmp_path / "alpaca/NSXUSD/1m/2026/01.parquet"
    path.parent.mkdir(parents=True)
    path.touch()

    report = inspect_lake(tmp_path)
    nsx = next(item for item in report["datasets"] if item["dataset"] == "alpaca/NSXUSD/1m")
    assert report["status"] == "degraded"
    assert nsx["status"] == "degraded"
    assert nsx["corrupt_files"] == [str(path)]
