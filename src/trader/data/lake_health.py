"""Read-only Parquet data-lake metadata health checks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]


def _month_range(first: tuple[int, int], last: tuple[int, int]) -> list[tuple[int, int]]:
    year, month = first
    result: list[tuple[int, int]] = []
    while (year, month) <= last:
        result.append((year, month))
        month += 1
        if month > 12:
            year, month = year + 1, 1
    return result


def _monthly_dataset(root: Path, symbol: str) -> dict[str, Any]:
    directory = root / "alpaca" / symbol / "1m"
    files = sorted(directory.glob("????/??.parquet"))
    months: list[tuple[int, int]] = []
    rows = 0
    corrupt_files: list[str] = []
    for path in files:
        year = int(path.parent.name)
        month = int(path.stem)
        months.append((year, month))
        try:
            rows += int(pq.ParquetFile(path).metadata.num_rows)
        except (OSError, ValueError, RuntimeError):
            corrupt_files.append(str(path))
    missing: list[str] = []
    if months:
        present = set(months)
        missing = [
            f"{year:04d}-{month:02d}"
            for year, month in _month_range(min(months), max(months))
            if (year, month) not in present
        ]
    return {
        "dataset": f"alpaca/{symbol}/1m",
        "files": len(files),
        "rows": rows,
        "first_month": f"{min(months)[0]:04d}-{min(months)[1]:02d}" if months else None,
        "latest_month": (f"{max(months)[0]:04d}-{max(months)[1]:02d}" if months else None),
        "missing_months": missing,
        "corrupt_files": corrupt_files,
        "status": "healthy" if files and not missing and not corrupt_files else "degraded",
    }


def _fred_dataset(root: Path) -> dict[str, Any]:
    files = sorted((root / "fred").glob("*.parquet"))
    rows = 0
    corrupt_files: list[str] = []
    for path in files:
        try:
            rows += int(pq.ParquetFile(path).metadata.num_rows)
        except (OSError, ValueError, RuntimeError):
            corrupt_files.append(str(path))
    return {
        "dataset": "fred",
        "files": len(files),
        "rows": rows,
        "corrupt_files": corrupt_files,
        "status": "healthy" if files and not corrupt_files else "degraded",
    }


def _not_provisioned_dataset(dataset: str) -> dict[str, Any]:
    return {
        "dataset": dataset,
        "files": 0,
        "rows": 0,
        "first_month": None,
        "latest_month": None,
        "missing_months": [],
        "corrupt_files": [],
        "status": "not_provisioned",
    }


def inspect_lake(root: str | Path) -> dict[str, Any]:
    """Return metadata-only health for the expected Alpaca and FRED datasets."""

    lake = Path(root)
    if not lake.is_dir():
        return {
            "lake": str(lake),
            "read_only": True,
            "datasets": [
                _not_provisioned_dataset(f"alpaca/{symbol}/1m")
                for symbol in ("NSXUSD", "XAUUSD")
            ]
            + [_not_provisioned_dataset("fred")],
            "status": "not_provisioned",
        }
    datasets = [_monthly_dataset(lake, symbol) for symbol in ("NSXUSD", "XAUUSD")]
    datasets.append(_fred_dataset(lake))
    return {
        "lake": str(lake),
        "read_only": True,
        "datasets": datasets,
        "status": "healthy" if all(item["status"] == "healthy" for item in datasets) else "degraded",
    }
