"""Shared helpers for the outside-data downloaders: bounded HTTP, month ranges, atomic Parquet."""

from __future__ import annotations

import os
import tempfile
import urllib.request
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa  # type: ignore[import-untyped]
import pyarrow.parquet as pq  # type: ignore[import-untyped]

MAX_RESPONSE_BYTES = 64 * 1024 * 1024
TIMEOUT_SECONDS = 60.0

Opener = Callable[[urllib.request.Request], bytes]


def default_opener(request: urllib.request.Request) -> bytes:
    """Fetch one HTTPS URL with a timeout and a hard size limit."""
    if not request.full_url.startswith("https://"):
        raise ValueError("outside data is fetched over HTTPS only")
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        body: bytes = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("outside data response is too large")
    return body


def month_ranges(start: datetime, end: datetime) -> Iterator[tuple[datetime, datetime]]:
    """Yield (month start, next month start) pairs clipped to [start, end)."""
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("start and end must be timezone-aware")
    cursor = start.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last = end.astimezone(UTC)
    while cursor < last:
        nxt = (
            cursor.replace(year=cursor.year + 1, month=1)
            if cursor.month == 12
            else cursor.replace(month=cursor.month + 1)
        )
        yield max(cursor, start.astimezone(UTC)), min(nxt, last)
        cursor = nxt


def write_parquet(path: Path, rows: Sequence[Mapping[str, Any]], schema: pa.Schema) -> None:
    """Write rows to Parquet through a temporary file, so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(list(rows), schema=schema)
    handle, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    os.close(handle)
    try:
        pq.write_table(table, name)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
