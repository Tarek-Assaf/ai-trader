"""Minute bars with real volume from Alpaca market data (QQQ for Nasdaq, GLD for gold).

Keys come from the environment (ALPACA_KEY_ID, ALPACA_SECRET_KEY) and are never printed,
logged or written to disk. The free plan serves full-market (SIP) bars that are older than
15 minutes, so the download stops 20 minutes before now. Research only: no broker, no orders.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.parse
import urllib.request
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa  # type: ignore[import-untyped]

from trader.data.external.common import Opener, default_opener, month_ranges, write_parquet

BASE = "https://data.alpaca.markets/v2/stocks/bars"
PAGE_LIMIT = 10000
MAX_PAGES_PER_MONTH = 40
FREE_PLAN_DELAY = timedelta(minutes=20)
SYMBOLS = {"NSXUSD": "QQQ", "XAUUSD": "GLD"}
SCHEMA = pa.schema(
    [
        ("ts_utc", pa.timestamp("us", tz="UTC")),
        ("open", pa.float64()),
        ("high", pa.float64()),
        ("low", pa.float64()),
        ("close", pa.float64()),
        ("volume", pa.int64()),
        ("trades", pa.int64()),
        ("vwap", pa.float64()),
    ]
)


def credentials(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    env = os.environ if environ is None else environ
    key, secret = env.get("ALPACA_KEY_ID", ""), env.get("ALPACA_SECRET_KEY", "")
    if not key or not secret:
        raise RuntimeError("ALPACA_KEY_ID and ALPACA_SECRET_KEY must be set in the environment")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}


def bars_url(symbol: str, start: datetime, end: datetime, page_token: str | None) -> str:
    query = {
        "symbols": symbol,
        "timeframe": "1Min",
        "start": start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end": end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "limit": str(PAGE_LIMIT),
        "adjustment": "raw",
        "feed": "sip",
        "sort": "asc",
    }
    if page_token:
        query["page_token"] = page_token
    return f"{BASE}?{urllib.parse.urlencode(query)}"


def parse_bars(payload: Mapping[str, Any], symbol: str) -> list[dict[str, Any]]:
    rows = []
    for bar in (payload.get("bars") or {}).get(symbol) or []:
        stamp = datetime.fromisoformat(str(bar["t"]).replace("Z", "+00:00")).astimezone(UTC)
        rows.append(
            {
                "ts_utc": stamp,
                "open": float(bar["o"]),
                "high": float(bar["h"]),
                "low": float(bar["l"]),
                "close": float(bar["c"]),
                "volume": int(bar["v"]),
                "trades": int(bar.get("n", 0)),
                "vwap": float(bar.get("vw", bar["c"])),
            }
        )
    return rows


def fetch_month(
    symbol: str,
    start: datetime,
    end: datetime,
    headers: Mapping[str, str],
    opener: Opener = default_opener,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    token: str | None = None
    for _ in range(MAX_PAGES_PER_MONTH):
        request = urllib.request.Request(  # noqa: S310
            bars_url(symbol, start, end, token), headers=dict(headers)
        )
        payload = json.loads(opener(request))
        rows.extend(parse_bars(payload, symbol))
        token = payload.get("next_page_token")
        if not token:
            return rows
    raise RuntimeError("Alpaca paging did not finish inside the page limit")


def month_path(root: Path, instrument: str, month: datetime) -> Path:
    return root / "alpaca" / instrument / "1m" / f"{month.year:04d}" / f"{month.month:02d}.parquet"


def download(
    root: Path,
    instrument: str,
    start: datetime,
    end: datetime,
    *,
    opener: Opener = default_opener,
    environ: Mapping[str, str] | None = None,
    now: datetime | None = None,
    force: bool = False,
) -> dict[str, int]:
    """Download every missing month; a finished past month is never fetched twice."""
    symbol = SYMBOLS[instrument]
    headers = credentials(environ)
    cutoff = (now or datetime.now(UTC)) - FREE_PLAN_DELAY
    summary = {"months_fetched": 0, "months_skipped": 0, "bars": 0}
    for first, last in month_ranges(start, min(end, cutoff)):
        path = month_path(root, instrument, first)
        month_end_known = last <= cutoff and last.day == 1
        if path.exists() and month_end_known and not force:
            summary["months_skipped"] += 1
            continue
        rows = fetch_month(symbol, first, last, headers, opener)
        write_parquet(path, rows, SCHEMA)
        summary["months_fetched"] += 1
        summary["bars"] += len(rows)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--instrument", choices=sorted(SYMBOLS), required=True)
    parser.add_argument("--start", required=True, help="YYYY-MM-DD (UTC)")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD (UTC)")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    start = datetime.fromisoformat(args.start).replace(tzinfo=UTC)
    end = datetime.fromisoformat(args.end).replace(tzinfo=UTC)
    print(json.dumps(download(args.root, args.instrument, start, end, force=args.force)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
