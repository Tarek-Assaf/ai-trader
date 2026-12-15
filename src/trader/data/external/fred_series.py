"""Daily macro series from FRED's public CSV download (no key needed).

Series: Nasdaq-100 index, VIX, 2y and 10y Treasury yields, trade-weighted dollar, WTI oil,
10y breakeven inflation, fed funds. Research only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa  # type: ignore[import-untyped]

from trader.data.external.common import Opener, default_opener, write_parquet

BASE = "https://fred.stlouisfed.org/graph/fredgraph.csv"
SERIES = {
    "NASDAQ100": "Nasdaq-100 index, daily close",
    "VIXCLS": "CBOE volatility index, daily close",
    "DGS2": "2-year Treasury yield",
    "DGS10": "10-year Treasury yield",
    "DTWEXBGS": "Trade-weighted US dollar (broad)",
    "DCOILWTICO": "WTI crude oil price",
    "T10YIE": "10-year breakeven inflation rate",
    "DFF": "Effective fed funds rate",
}
SCHEMA = pa.schema([("date", pa.date32()), ("value", pa.float64())])


def series_url(series_id: str) -> str:
    return f"{BASE}?{urllib.parse.urlencode({'id': series_id})}"


def parse_csv(text: str, series_id: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or series_id not in reader.fieldnames:
        raise ValueError(f"FRED response for {series_id} has no {series_id} column")
    rows: list[dict[str, Any]] = []
    for record in reader:
        raw = (record[series_id] or "").strip()
        if raw in {"", "."}:  # FRED marks holidays and missing days with a dot
            continue
        day = date.fromisoformat(record[reader.fieldnames[0]])
        rows.append({"date": day, "value": float(raw)})
    return rows


def download(root: Path, series_ids: list[str], opener: Opener = default_opener) -> dict[str, int]:
    counts: dict[str, int] = {}
    for series_id in series_ids:
        if series_id not in SERIES:
            raise ValueError(f"unknown FRED series {series_id}")
        request = urllib.request.Request(series_url(series_id))  # noqa: S310
        rows = parse_csv(opener(request).decode("utf-8"), series_id)
        write_parquet(root / "fred" / f"{series_id}.parquet", rows, SCHEMA)
        counts[series_id] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--series", nargs="*", default=sorted(SERIES))
    args = parser.parse_args(argv)
    result = download(args.root, list(args.series))
    print(json.dumps({"series": result, "fetched_at": datetime.now(UTC).isoformat()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
