from __future__ import annotations

import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]
import pytest

from trader.data.external import alpaca_bars, fred_series
from trader.data.external.common import month_ranges

ENV = {"ALPACA_KEY_ID": "k", "ALPACA_SECRET_KEY": "s"}


def _bar(minute: int, volume: int = 100) -> dict[str, Any]:
    return {
        "t": f"2024-03-04T14:{minute:02d}:00Z",
        "o": 1.0,
        "h": 2.0,
        "l": 0.5,
        "c": 1.5,
        "v": volume,
        "n": 7,
        "vw": 1.4,
    }


def test_month_ranges_clip_to_the_requested_window() -> None:
    start = datetime(2024, 11, 15, tzinfo=UTC)
    end = datetime(2025, 2, 10, tzinfo=UTC)
    spans = list(month_ranges(start, end))
    assert spans[0][0] == start
    assert spans[-1][1] == end
    assert [s[0].month for s in spans] == [11, 12, 1, 2]
    with pytest.raises(ValueError):
        list(month_ranges(datetime(2024, 1, 1), end))


def test_credentials_are_required_and_never_in_the_url() -> None:
    with pytest.raises(RuntimeError):
        alpaca_bars.credentials({})
    url = alpaca_bars.bars_url(
        "QQQ", datetime(2024, 3, 1, tzinfo=UTC), datetime(2024, 4, 1, tzinfo=UTC), None
    )
    assert "feed=sip" in url and "timeframe=1Min" in url
    assert "k" not in alpaca_bars.credentials(ENV)["APCA-API-KEY-ID"][1:]


def test_alpaca_pages_are_followed_and_saved_once(tmp_path: Path) -> None:
    calls: list[str] = []

    def opener(request: urllib.request.Request) -> bytes:
        calls.append(request.full_url)
        assert request.get_header("Apca-api-key-id") == "k"
        if "page_token=p2" in request.full_url:
            return json.dumps({"bars": {"QQQ": [_bar(2)]}, "next_page_token": None}).encode()
        return json.dumps({"bars": {"QQQ": [_bar(0), _bar(1)]}, "next_page_token": "p2"}).encode()

    now = datetime(2024, 6, 1, tzinfo=UTC)
    summary = alpaca_bars.download(
        tmp_path,
        "NSXUSD",
        datetime(2024, 3, 1, tzinfo=UTC),
        datetime(2024, 4, 1, tzinfo=UTC),
        opener=opener,
        environ=ENV,
        now=now,
    )
    assert summary == {"months_fetched": 1, "months_skipped": 0, "bars": 3}
    table = pq.read_table(
        alpaca_bars.month_path(tmp_path, "NSXUSD", datetime(2024, 3, 1, tzinfo=UTC))
    )
    assert table.num_rows == 3 and table.column("volume").to_pylist() == [100, 100, 100]
    again = alpaca_bars.download(
        tmp_path,
        "NSXUSD",
        datetime(2024, 3, 1, tzinfo=UTC),
        datetime(2024, 4, 1, tzinfo=UTC),
        opener=opener,
        environ=ENV,
        now=now,
    )
    assert again["months_skipped"] == 1 and again["months_fetched"] == 0
    assert len(calls) == 2  # the second run fetched nothing


def test_alpaca_stops_before_the_free_plan_delay(tmp_path: Path) -> None:
    seen: list[str] = []

    def opener(request: urllib.request.Request) -> bytes:
        seen.append(request.full_url)
        return json.dumps({"bars": {"QQQ": []}, "next_page_token": None}).encode()

    now = datetime(2024, 3, 10, 12, 0, tzinfo=UTC)
    alpaca_bars.download(
        tmp_path,
        "NSXUSD",
        datetime(2024, 3, 1, tzinfo=UTC),
        datetime(2024, 3, 10, 12, 0, tzinfo=UTC),
        opener=opener,
        environ=ENV,
        now=now,
    )
    assert "end=2024-03-10T11%3A40%3A00Z" in seen[0]


def test_alpaca_paging_has_a_limit(tmp_path: Path) -> None:
    def opener(request: urllib.request.Request) -> bytes:
        return json.dumps({"bars": {"QQQ": [_bar(0)]}, "next_page_token": "again"}).encode()

    with pytest.raises(RuntimeError):
        alpaca_bars.fetch_month(
            "QQQ",
            datetime(2024, 3, 1, tzinfo=UTC),
            datetime(2024, 4, 1, tzinfo=UTC),
            alpaca_bars.credentials(ENV),
            opener,
        )


def test_fred_csv_skips_missing_days_and_rejects_wrong_files(tmp_path: Path) -> None:
    text = "observation_date,VIXCLS\n2024-03-01,13.1\n2024-03-02,.\n2024-03-04,14.2\n"
    rows = fred_series.parse_csv(text, "VIXCLS")
    assert [r["value"] for r in rows] == [13.1, 14.2]
    with pytest.raises(ValueError):
        fred_series.parse_csv(text, "DGS10")

    def opener(request: urllib.request.Request) -> bytes:
        return text.encode()

    counts = fred_series.download(tmp_path, ["VIXCLS"], opener)
    assert counts == {"VIXCLS": 2}
    assert pq.read_table(tmp_path / "fred" / "VIXCLS.parquet").num_rows == 2
    with pytest.raises(ValueError):
        fred_series.download(tmp_path, ["NOT_A_SERIES"], opener)


def test_downloads_refuse_plain_http() -> None:
    from trader.data.external.common import default_opener

    with pytest.raises(ValueError):
        default_opener(urllib.request.Request("http://example.com/x"))
