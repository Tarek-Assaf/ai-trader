import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from trader.research.event_news_loader import (
    EVENT_SCHEMA,
    parse_finnhub,
    parse_marketaux,
    parse_release_dates,
)
from trader.research.event_news_loader import (
    load_events as load_event_lake,
)
from trader.research.t418_event_news import load_events, load_trades, run_slice, write_report


def test_parse_release_dates_clips_and_normalizes() -> None:
    rows = parse_release_dates(
        {"release_dates": [{"release_id": 10, "release_date": "2024-01-12"}]},
        "CPI",
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 2, 1, tzinfo=UTC),
        datetime(2024, 1, 1, tzinfo=UTC),
    )
    assert rows[0]["event_id"] == "fred:10:2024-01-12"
    assert rows[0]["timestamp"].tzinfo == UTC


def test_parse_release_dates_accepts_fred_date_field_and_counts_discards() -> None:
    drops: dict[str, int] = {}
    rows = parse_release_dates(
        {
            "release_dates": [
                {"release_id": 10, "date": "2024-01-12"},
                {"release_id": 10, "date": "not-a-date"},
                {"release_id": 10},
            ]
        },
        "CPI",
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 2, 1, tzinfo=UTC),
        datetime(2024, 1, 1, tzinfo=UTC),
        drops,
    )
    assert rows[0]["event_id"] == "fred:10:2024-01-12"
    assert drops == {"invalid_date": 1, "missing_date": 1}


def test_parse_headline_payloads_are_bounded() -> None:
    marketaux = parse_marketaux(
        {
            "data": [
                {
                    "uuid": "u1",
                    "published_at": "2024-01-12T10:00:00Z",
                    "title": "headline",
                    "entities": [{"symbol": "qqq"}],
                }
            ]
        },
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 2, 1, tzinfo=UTC),
        datetime(2024, 1, 1, tzinfo=UTC),
    )
    finnhub = parse_finnhub(
        [{"id": 2, "datetime": 1705053600, "headline": "fh"}],
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 2, 1, tzinfo=UTC),
        datetime(2024, 1, 1, tzinfo=UTC),
        "QQQ",
    )
    assert marketaux[0]["source"] == "marketaux"
    assert marketaux[0]["symbol"] == "QQQ"
    assert finnhub[0]["source"] == "finnhub"


def test_runner_joins_event_windows_and_writes_report(tmp_path: Path) -> None:
    event_path = tmp_path / "events.parquet"
    events = [
        {
            "timestamp": datetime(2024, 1, 12, 10, tzinfo=UTC),
            "source": "fred",
            "kind": "release",
            "event_id": "fred:10:2024-01-12",
            "symbol": "",
            "title": "CPI",
            "release_name": "CPI",
            "actual": "",
            "fetched_at": datetime(2024, 1, 1, tzinfo=UTC),
        }
    ]
    pq.write_table(pa.Table.from_pylist(events, schema=EVENT_SCHEMA), event_path)
    trades_path = tmp_path / "trades.csv"
    trades_path.write_text(
        "trade_id,entry_time,exit_time,r_multiple\n"
        "a,2024-01-12T10:30:00+00:00,2024-01-12T11:00:00+00:00,1.0\n"
        "b,2024-02-12T10:30:00+00:00,2024-02-12T11:00:00+00:00,-1.0\n",
        encoding="utf-8",
    )
    result = run_slice(load_trades(trades_path, "15m"), load_events(event_path))
    assert result["trades"] == 2
    assert result["comparisons"]["15m"]["release_window"]["removed"] == 1
    output = tmp_path / "report.md"
    write_report(result, output)
    assert output.exists()
    assert output.with_suffix(".json").exists()


def test_load_events_bounds_finnhub_and_reports_coverage(tmp_path: Path) -> None:
    def opener(request: urllib.request.Request) -> bytes:
        url = str(getattr(request, "full_url", ""))
        if "fred/releases?" in url:
            return json.dumps({"releases": []}).encode()
        if "fred/release/dates?" in url:
            return json.dumps({"release_dates": []}).encode()
        if "marketaux.com" in url:
            raise AssertionError("Marketaux must remain dropped; Finnhub is the replacement")
        if "finnhub.io" in url:
            return json.dumps([]).encode()
        raise AssertionError(f"unexpected URL: {url}")

    result = load_event_lake(
        tmp_path,
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 3, 1, tzinfo=UTC),
        fred_api_key="fred",
        marketaux_api_key="marketaux",
        finnhub_api_key="finnhub",
        opener=opener,
        max_pages_per_month=1,
        finnhub_max_requests=3,
        finnhub_min_interval_seconds=0,
    )

    assert result["finnhub_requests"] == 3
    assert result["finnhub_request_limit_reached"] is True
    assert sum(item["requested"] for item in result["finnhub_coverage"].values()) == 3
    assert result["headline_provider"] == "finnhub"
    assert result["marketaux"]["status"] == "dropped"
