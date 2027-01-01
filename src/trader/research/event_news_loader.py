"""Read-only FRED release-calendar and Marketaux/Finnhub headline loader.

The loader writes a normalized UTC Parquet event lake for research. It never
touches broker, trading, risk, gate, pause/kill or live/demo state and never
logs API values.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa  # type: ignore[import-untyped]

from trader.data.external.common import Opener, default_opener, write_parquet

EVENT_SCHEMA = pa.schema(
    [
        ("timestamp", pa.timestamp("us", tz="UTC")),
        ("source", pa.string()),
        ("kind", pa.string()),
        ("event_id", pa.string()),
        ("symbol", pa.string()),
        ("title", pa.string()),
        ("release_name", pa.string()),
        ("actual", pa.string()),
        ("fetched_at", pa.timestamp("us", tz="UTC")),
    ]
)

FRED_RELEASE_NAMES: dict[str, tuple[str, ...]] = {
    "CPI": ("consumer price index", "cpi"),
    "NFP": ("employment situation", "employment"),
    "FOMC": ("federal open market committee", "fomc"),
    "GDP": ("gross domestic product", "gdp"),
    "PCE": ("personal income and outlays", "personal consumption expenditures", "pce"),
    "RETAIL_SALES": ("advance retail sales", "retail sales"),
    "JOBLESS_CLAIMS": ("initial claims", "jobless claims"),
    "ISM": ("ism manufacturing", "manufacturers' shipments", "institute for supply management"),
}
# These are only discovery fallbacks. The catalog is matched first by title.
FRED_RELEASE_FALLBACK_IDS = {
    "CPI": 10,
    "NFP": 50,
    "FOMC": 101,
    "GDP": 53,
    "PCE": 54,
    "RETAIL_SALES": 99,
    "JOBLESS_CLAIMS": 351,
    "ISM": 194,
}
SYMBOLS = ("QQQ", "SPY", "NDX", "GOLD")
JsonOpener = Callable[[urllib.request.Request], Mapping[str, Any]]


def _json_opener(opener: Opener) -> JsonOpener:
    def fetch(request: urllib.request.Request) -> Mapping[str, Any]:
        payload: Mapping[str, Any] = json.loads(opener(request).decode("utf-8"))
        return payload

    return fetch


def _request_json(url: str, params: Mapping[str, str], opener: JsonOpener) -> Mapping[str, Any]:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", headers={"Accept": "application/json"})
    return opener(request)


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def parse_release_dates(
    payload: Mapping[str, Any],
    release_name: str,
    start: datetime,
    end: datetime,
    fetched_at: datetime,
    drop_counts: dict[str, int] | None = None,
) -> list[dict[str, Any]]:
    def count_drop(reason: str) -> None:
        if drop_counts is not None:
            drop_counts[reason] = drop_counts.get(reason, 0) + 1

    rows: list[dict[str, Any]] = []
    for item in payload.get("release_dates", []):
        if not isinstance(item, Mapping):
            count_drop("non_mapping")
            continue
        raw = str(item.get("release_date") or item.get("date") or "").strip()
        if not raw:
            count_drop("missing_date")
            continue
        try:
            event_day = date.fromisoformat(raw[:10])
        except ValueError:
            count_drop("invalid_date")
            continue
        timestamp = datetime(event_day.year, event_day.month, event_day.day, tzinfo=UTC)
        if not (_utc(start) <= timestamp < _utc(end)):
            continue
        release_id = str(item.get("release_id", release_name))
        rows.append(
            {
                "timestamp": timestamp,
                "source": "fred",
                "kind": "release",
                "event_id": f"fred:{release_id}:{event_day.isoformat()}",
                "symbol": "",
                "title": release_name,
                "release_name": release_name,
                "actual": "",
                "fetched_at": _utc(fetched_at),
            }
        )
    return rows


def _match_release_id(catalog: Iterable[Mapping[str, Any]], key: str) -> str | None:
    terms = FRED_RELEASE_NAMES[key]
    for item in catalog:
        title = str(item.get("name", item.get("release_name", ""))).casefold()
        if any(term in title for term in terms):
            candidate = item.get("id", item.get("release_id"))
            if candidate is not None:
                return str(candidate)
    fallback = FRED_RELEASE_FALLBACK_IDS.get(key)
    return str(fallback) if fallback is not None else None


def load_fred_releases(
    api_key: str,
    start: datetime,
    end: datetime,
    opener: JsonOpener,
    fetched_at: datetime,
) -> tuple[list[dict[str, Any]], list[str], dict[str, int]]:
    base = "https://api.stlouisfed.org/fred"
    catalog_payload = _request_json(
        f"{base}/releases",
        {"api_key": api_key, "file_type": "json", "limit": "1000"},
        opener,
    )
    catalog = catalog_payload.get("releases", [])
    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    drop_counts: dict[str, int] = {}
    for key in FRED_RELEASE_NAMES:
        release_id = _match_release_id(catalog, key)
        if release_id is None:
            missing.append(key)
            continue
        payload = _request_json(
            f"{base}/release/dates",
            {
                "api_key": api_key,
                "file_type": "json",
                "release_id": release_id,
                "realtime_start": _utc(start).date().isoformat(),
                "realtime_end": _utc(end).date().isoformat(),
                "limit": "1000",
            },
            opener,
        )
        rows.extend(parse_release_dates(payload, key, start, end, fetched_at, drop_counts))
    return _dedupe(rows), missing, drop_counts


def parse_marketaux(
    payload: Mapping[str, Any], start: datetime, end: datetime, fetched_at: datetime
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in payload.get("data", []):
        if not isinstance(item, Mapping):
            continue
        raw_time = str(item.get("published_at", "")).strip()
        try:
            timestamp = datetime.fromisoformat(raw_time.replace("Z", "+00:00"))
        except ValueError:
            continue
        timestamp = _utc(timestamp)
        if not (_utc(start) <= timestamp < _utc(end)):
            continue
        entities = item.get("entities", [])
        symbols = [
            str(entity.get("symbol", "")).upper()
            for entity in entities
            if isinstance(entity, Mapping) and entity.get("symbol")
        ]
        rows.append(
            {
                "timestamp": timestamp,
                "source": "marketaux",
                "kind": "headline",
                "event_id": f"marketaux:{item.get('uuid', item.get('id', timestamp.isoformat()))}",
                "symbol": ",".join(sorted(set(symbols))),
                "title": str(item.get("title", ""))[:1000],
                "release_name": "",
                "actual": "",
                "fetched_at": _utc(fetched_at),
            }
        )
    return rows


def parse_finnhub(
    payload: Any, start: datetime, end: datetime, fetched_at: datetime, symbol: str
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not isinstance(payload, list):
        return rows
    for item in payload:
        if not isinstance(item, Mapping):
            continue
        try:
            timestamp = datetime.fromtimestamp(float(item.get("datetime", 0)), tz=UTC)
        except (TypeError, ValueError, OSError):
            continue
        if not (_utc(start) <= timestamp < _utc(end)):
            continue
        event_id = str(
            item.get("id", f"{symbol}:{timestamp.isoformat()}:{item.get('headline', '')}")
        )
        rows.append(
            {
                "timestamp": timestamp,
                "source": "finnhub",
                "kind": "headline",
                "event_id": f"finnhub:{event_id}",
                "symbol": symbol,
                "title": str(item.get("headline", ""))[:1000],
                "release_name": "",
                "actual": "",
                "fetched_at": _utc(fetched_at),
            }
        )
    return rows


def _dedupe(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        result[str(row["event_id"])] = dict(row)
    return sorted(result.values(), key=lambda row: (row["timestamp"], row["event_id"]))


def _month_ranges(start: datetime, end: datetime) -> Iterable[tuple[datetime, datetime]]:
    cursor = _utc(start).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    finish = _utc(end)
    while cursor < finish:
        next_month = (
            cursor.replace(year=cursor.year + 1, month=1)
            if cursor.month == 12
            else cursor.replace(month=cursor.month + 1)
        )
        yield max(cursor, _utc(start)), min(next_month, finish)
        cursor = next_month


def load_events(
    root: Path,
    start: datetime,
    end: datetime,
    *,
    fred_api_key: str,
    marketaux_api_key: str,
    finnhub_api_key: str,
    opener: Opener = default_opener,
    max_pages_per_month: int = 10,
    finnhub_max_requests: int = 120,
    finnhub_min_interval_seconds: float = 0.25,
) -> dict[str, Any]:
    if not all((fred_api_key, marketaux_api_key, finnhub_api_key)):
        raise ValueError("FRED_API_KEY, MARKETAUX_API_KEY and FINNHUB_API_KEY are required")
    json_opener = _json_opener(opener)
    fetched_at = datetime.now(UTC)
    rows: list[dict[str, Any]] = []
    errors: dict[str, Any] = {}
    missing_releases: list[str] = []
    finnhub_coverage: dict[str, dict[str, Any]] = {
        symbol: {"requested": 0, "succeeded": 0, "rows": 0, "errors": {}}
        for symbol in SYMBOLS
    }
    finnhub_requests = 0
    finnhub_limit_reached = False
    last_finnhub_request_at: float | None = None
    fred_drop_counts: dict[str, int] = {}
    try:
        fred_rows, missing_releases, fred_drop_counts = load_fred_releases(
            fred_api_key, start, end, json_opener, fetched_at
        )
        rows.extend(fred_rows)
    except Exception as exc:  # research run reports the provider failure, never fakes data
        errors["fred"] = type(exc).__name__
    for month_start, month_end in _month_ranges(start, end):
        for page in range(1, max_pages_per_month + 1):
            try:
                payload = _request_json(
                    "https://api.marketaux.com/v1/news/all",
                    {
                        "api_token": marketaux_api_key,
                        "symbols": ",".join(SYMBOLS),
                        "published_after": month_start.isoformat(),
                        "published_before": month_end.isoformat(),
                        "language": "en",
                        "limit": "100",
                        "page": str(page),
                    },
                    json_opener,
                )
                page_rows = parse_marketaux(payload, start, end, fetched_at)
                rows.extend(page_rows)
                if len(payload.get("data", [])) < 100:
                    break
            except Exception as exc:
                errors["marketaux"] = type(exc).__name__
                break
        for symbol in SYMBOLS:
            if finnhub_requests >= finnhub_max_requests:
                finnhub_limit_reached = True
                break
            if last_finnhub_request_at is not None:
                wait_seconds = finnhub_min_interval_seconds - (
                    time.monotonic() - last_finnhub_request_at
                )
                if wait_seconds > 0:
                    time.sleep(wait_seconds)
            last_finnhub_request_at = time.monotonic()
            finnhub_requests += 1
            month_key = month_start.strftime("%Y-%m")
            symbol_stats = finnhub_coverage[symbol]
            symbol_stats["requested"] += 1
            try:
                payload = _request_json(
                    "https://finnhub.io/api/v1/company-news",
                    {
                        "token": finnhub_api_key,
                        "symbol": symbol,
                        "from": month_start.date().isoformat(),
                        "to": (month_end - timedelta(days=1)).date().isoformat(),
                    },
                    json_opener,
                )
                parsed_rows = parse_finnhub(payload, start, end, fetched_at, symbol)
                rows.extend(parsed_rows)
                symbol_stats["succeeded"] += 1
                symbol_stats["rows"] += len(parsed_rows)
            except Exception as exc:
                reason = type(exc).__name__
                symbol_stats["errors"][month_key] = reason
                errors.setdefault("finnhub", {})[f"{symbol}:{month_key}"] = reason
    unique = _dedupe(rows)
    write_parquet(root / "events" / "events.parquet", unique, EVENT_SCHEMA)
    coverage: dict[str, dict[str, int]] = {}
    for row in unique:
        year = str(row["timestamp"].year)
        source = str(row["source"])
        coverage.setdefault(year, {}).setdefault(source, 0)
        coverage[year][source] += 1
    result = {
        "start": _utc(start).isoformat(),
        "end": _utc(end).isoformat(),
        "fetched_at": fetched_at.isoformat(),
        "rows": len(unique),
        "coverage": coverage,
        "missing_releases": sorted(set(missing_releases)),
        "fred_rows_dropped": sum(fred_drop_counts.values()),
        "fred_drop_reasons": fred_drop_counts,
        "finnhub_coverage": finnhub_coverage,
        "finnhub_requests": finnhub_requests,
        "finnhub_request_limit": finnhub_max_requests,
        "finnhub_request_limit_reached": finnhub_limit_reached,
        "errors": errors,
    }
    (root / "events" / "coverage.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--start", default="2020-01-01T00:00:00+00:00")
    parser.add_argument("--end", default=datetime.now(UTC).isoformat())
    parser.add_argument("--max-pages-per-month", type=int, default=10)
    parser.add_argument("--finnhub-max-requests", type=int, default=120)
    parser.add_argument("--finnhub-min-interval-seconds", type=float, default=0.25)
    args = parser.parse_args(argv)
    result = load_events(
        args.root,
        datetime.fromisoformat(args.start),
        datetime.fromisoformat(args.end),
        fred_api_key=os.environ.get("FRED_API_KEY", ""),
        marketaux_api_key=os.environ.get("MARKETAUX_API_KEY", ""),
        finnhub_api_key=os.environ.get("FINNHUB_API_KEY", ""),
        max_pages_per_month=args.max_pages_per_month,
        finnhub_max_requests=args.finnhub_max_requests,
        finnhub_min_interval_seconds=args.finnhub_min_interval_seconds,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
