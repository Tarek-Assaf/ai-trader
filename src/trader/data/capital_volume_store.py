"""Shadow-only Parquet store for broker candle volume.

This module is intentionally not imported by the recorder or any trading consumer. Wiring it
into runtime services requires a separate owner-visible deployment hand-off.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa  # type: ignore[import-untyped]
import pyarrow.parquet as pq  # type: ignore[import-untyped]

from trader.data.capital_volume import VolumeRejectionMetric, validate_last_traded_volume

_SCHEMA = pa.schema(
    [
        ("epic", pa.string()),
        ("ts_utc", pa.timestamp("us", tz="UTC")),
        ("resolution", pa.string()),
        ("last_traded_volume", pa.uint64()),
        ("source", pa.string()),
        ("lineage_tag", pa.string()),
    ]
)
_SOURCE_RANK = {"capital_ws": 1, "capital_rest": 2}
_LINEAGE = "capital_last_traded_volume_v1"


@dataclass(frozen=True, slots=True)
class VolumeBar:
    epic: str
    ts_utc: datetime
    resolution: str
    last_traded_volume: Any
    source: str


class CapitalVolumeStore:
    """Atomically upsert one canonical row per broker volume bar."""

    def __init__(self, lake_root: str | Path) -> None:
        self._root = Path(lake_root)
        self.rejection_metric = VolumeRejectionMetric()

    @staticmethod
    def _minute(stamp: datetime) -> datetime:
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("volume timestamps must be timezone-aware")
        return stamp.astimezone(UTC).replace(second=0, microsecond=0)

    def _path(self, symbol: str, minute: datetime) -> Path:
        return (
            self._root
            / symbol
            / "1m_capital_volume"
            / f"{minute.year:04d}"
            / f"{minute.month:02d}.parquet"
        )

    @staticmethod
    def _key(row: dict[str, Any]) -> tuple[str, datetime, str]:
        return row["epic"], row["ts_utc"], row["resolution"]

    @staticmethod
    def _read_rows(path: Path) -> dict[tuple[str, datetime, str], dict[str, Any]]:
        if not path.exists():
            return {}
        rows = pq.read_table(path).to_pylist()
        keyed: dict[tuple[str, datetime, str], dict[str, Any]] = {}
        for row in rows:
            key = CapitalVolumeStore._key(row)
            if key in keyed:
                raise ValueError(f"duplicate volume key in {path}: {key}")
            keyed[key] = row
        return keyed

    def upsert(self, symbol: str, bar: VolumeBar) -> bool:
        """Insert or source-precedence-upsert a row; return whether the file changed."""

        if not symbol or not bar.epic or not bar.resolution:
            raise ValueError("symbol, epic and resolution are required")
        if bar.source not in _SOURCE_RANK:
            raise ValueError(f"unsupported volume source: {bar.source}")
        minute = self._minute(bar.ts_utc)
        validation = validate_last_traded_volume(bar.last_traded_volume)
        self.rejection_metric.observe(validation)
        path = self._path(symbol, minute)
        rows = self._read_rows(path)
        key = (bar.epic, minute, bar.resolution)
        existing = rows.get(key)
        if existing is not None:
            old_rank = _SOURCE_RANK.get(existing["source"], 0)
            new_rank = _SOURCE_RANK[bar.source]
            if old_rank > new_rank:
                return False
            if (
                old_rank == new_rank
                and existing["last_traded_volume"] == validation.value
                and existing["source"] == bar.source
            ):
                return False
        rows[key] = {
            "epic": bar.epic,
            "ts_utc": minute,
            "resolution": bar.resolution,
            "last_traded_volume": validation.value,
            "source": bar.source,
            "lineage_tag": _LINEAGE,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(prefix=f".{path.stem}.", suffix=".tmp", dir=path.parent)
        os.close(descriptor)
        temporary = Path(name)
        try:
            table = pa.Table.from_pylist(sorted(rows.values(), key=self._key), schema=_SCHEMA)
            pq.write_table(table, temporary)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
        return True
