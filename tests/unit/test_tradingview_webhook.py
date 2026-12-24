"""The TradingView alert route: authenticated, fresh, de-duplicated, and nothing else."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import trader.api.tradingview as tv
from trader.api.app import app as real_app
from trader.execution.brokers.base import Direction

SECRET = "test_" + "x" * 30  # not a real secret


class _Runner:
    def __init__(self) -> None:
        self.calls: list[Direction] = []
        self.references: list[object] = []
        self.plans: list[dict[str, object]] = []

    def on_external_signal(self, direction: Direction, **kwargs: object) -> SimpleNamespace:
        self.calls.append(direction)
        self.references.append(kwargs.get("reference_price"))
        self.plans.append(kwargs)
        return SimpleNamespace(action="SUBMITTED", reason="entry_submitted")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("TRADINGVIEW_WEBHOOK_SECRET", SECRET)
    tv._last_accepted.clear()
    clock = {"now": datetime(2026, 10, 28, 20, 12, 4, tzinfo=UTC), "mono": 1000.0}
    monkeypatch.setattr(tv, "_now", lambda: clock["now"])
    monkeypatch.setattr(tv, "_monotonic", lambda: clock["mono"])
    app = FastAPI()
    app.include_router(tv.router)
    runner = _Runner()
    app.state.tai_demo_runtime = SimpleNamespace(runner=runner)
    test_client = TestClient(app)
    test_client.runner = runner
    test_client.clock = clock
    return test_client


def _post(client, **body):
    return client.post("/webhooks/tradingview", json=body)


def test_valid_buy_alert_reaches_the_runner(client) -> None:
    response = _post(client, secret=SECRET, signal="buy")
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    assert client.runner.calls == [Direction.BUY]


def test_wrong_or_missing_secret_is_forbidden_and_trades_nothing(client) -> None:
    assert _post(client, secret="nope", signal="BUY").status_code == 403
    assert _post(client, signal="BUY").status_code == 403
    assert client.runner.calls == []


def test_route_is_off_when_no_secret_is_configured(client, monkeypatch) -> None:
    monkeypatch.delenv("TRADINGVIEW_WEBHOOK_SECRET")
    assert _post(client, secret=SECRET, signal="BUY").status_code == 404
    monkeypatch.setenv("TRADINGVIEW_WEBHOOK_SECRET", "short")
    assert _post(client, secret="short", signal="BUY").status_code == 404


def test_other_events_are_acknowledged_but_never_trade(client) -> None:
    for name in ("TP1", "TP3", "STOP LOSS", "BREAK EVEN", ""):
        response = _post(client, secret=SECRET, signal=name)
        assert response.json()["status"] == "ignored"
    assert client.runner.calls == []


def test_a_mid_bar_alert_is_not_traded(client) -> None:
    client.clock["now"] = datetime(2026, 10, 28, 20, 13, 58, tzinfo=UTC)  # 118 s into the bar
    assert _post(client, secret=SECRET, signal="SELL").json()["status"] == "stale"
    assert client.runner.calls == []


def test_a_repeated_alert_is_traded_once(client) -> None:
    assert _post(client, secret=SECRET, signal="BUY").json()["status"] == "accepted"
    assert _post(client, secret=SECRET, signal="BUY").json()["status"] == "duplicate"
    client.clock["mono"] += 200
    assert _post(client, secret=SECRET, signal="BUY").json()["status"] == "accepted"
    assert client.runner.calls == [Direction.BUY, Direction.BUY]


def test_malformed_and_oversized_bodies_are_rejected(client) -> None:
    assert client.post("/webhooks/tradingview", content=b"TAI TRADING BUY").status_code == 400
    assert client.post("/webhooks/tradingview", content=b"[1,2]").status_code == 400
    big = b'{"secret":"' + b"x" * 5000 + b'"}'
    assert client.post("/webhooks/tradingview", content=big).status_code == 413


def test_runtime_not_ready_is_a_503(client) -> None:
    client.app.state.tai_demo_runtime = None
    assert _post(client, secret=SECRET, signal="BUY").status_code == 503


def test_requests_through_a_public_tunnel_reach_only_the_alert_route(monkeypatch) -> None:
    monkeypatch.setenv("TRADINGVIEW_WEBHOOK_SECRET", SECRET)
    local = TestClient(real_app)
    tunnelled = {"X-Forwarded-For": "52.89.214.238"}
    assert local.get("/health", headers=tunnelled).status_code == 404
    kill = local.post("/control/kill", headers=tunnelled, json={"totp_code": "123456"})
    assert kill.status_code == 404
    # the alert route itself is reachable through the tunnel (wrong secret -> 403)
    wrong = local.post("/webhooks/tradingview", headers=tunnelled, json={"secret": "x"})
    assert wrong.status_code == 403
    assert local.get("/health").status_code == 200


def test_symbol_routes_the_alert_to_that_instruments_runner(client) -> None:
    us100, gold = _Runner(), _Runner()
    client.app.state.tai_demo_runtime = SimpleNamespace(
        runner=us100,
        adapters={
            "US100": SimpleNamespace(runner=us100),
            "GOLD": SimpleNamespace(runner=gold),
        },
    )
    assert _post(client, secret=SECRET, signal="SELL", symbol="XAUUSD").json()["status"] == (
        "accepted"
    )
    assert _post(client, secret=SECRET, signal="BUY", symbol="NAS100").json()["status"] == (
        "accepted"
    )
    assert gold.calls == [Direction.SELL] and us100.calls == [Direction.BUY]
    assert _post(client, secret=SECRET, signal="BUY", symbol="DAX").status_code == 503
    assert _post(client, secret=SECRET, signal="BUY", symbol="NAS100").json()["status"] == (
        "duplicate"
    )


def test_a_failing_runner_still_gets_a_fast_accepted_reply(client) -> None:
    def boom(direction: Direction) -> None:
        raise RuntimeError("broker down")

    client.runner.on_external_signal = boom
    response = _post(client, secret=SECRET, signal="BUY")
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_alerts_just_before_or_after_the_bar_close_are_traded(client) -> None:
    client.clock["now"] = datetime(2026, 10, 28, 20, 14, 58, tzinfo=UTC)  # 178 s: bar closing
    assert _post(client, secret=SECRET, signal="SELL").json()["status"] == "accepted"
    client.clock["now"] = datetime(2026, 10, 28, 20, 15, 40, tzinfo=UTC)  # 40 s after
    assert _post(client, secret=SECRET, signal="BUY").json()["status"] == "accepted"


def test_the_close_price_in_the_alert_is_passed_on_when_usable(client) -> None:
    assert _post(client, secret=SECRET, signal="SELL", close=29395.0).json()["status"] == "accepted"
    client.clock["mono"] += 500
    assert _post(client, secret=SECRET, signal="SELL", close="oops").json()["status"] == "accepted"
    client.clock["mono"] += 500
    assert _post(client, secret=SECRET, signal="SELL", close=-5).json()["status"] == "accepted"
    assert client.runner.references == [Decimal("29395.0"), None, None]


def test_explicit_tradingview_plan_is_forwarded_without_raw_payload(client) -> None:
    response = _post(
        client,
        secret=SECRET,
        signal="BUY",
        close="100.1",
        entry="100",
        stop="99",
        tp1="101",
        tp2="102",
        tp3="103",
    )
    assert response.json()["status"] == "accepted"
    assert client.runner.plans[0]["entry_price"] == Decimal("100")
    assert client.runner.plans[0]["stop_price"] == Decimal("99")
    assert client.runner.plans[0]["target_prices"] == (
        Decimal("101"),
        Decimal("102"),
        Decimal("103"),
    )


def test_alert_context_captures_top_level_volume_and_news_without_raw_payload(client) -> None:
    response = _post(
        client,
        secret=SECRET,
        signal="BUY",
        volume={"volume": "12", "relative_volume": "1.4", "payload": "drop-me"},
        news={"event_id": "calendar-1", "impact": "high", "payload": "drop-me"},
    )
    assert response.json()["status"] == "accepted"
    context = client.runner.plans[0]["market_context"]
    assert context["volume"]["volume"] == "12"
    assert context["volume"]["relative_volume"] == "1.4"
    assert context["news"]["event_id"] == "calendar-1"
    assert context["news"]["impact"] == "high"
    assert "payload" not in context["volume"]
    assert "payload" not in context["news"]


def test_partial_or_invalid_tradingview_plan_is_rejected(client) -> None:
    response = _post(client, secret=SECRET, signal="BUY", entry="100")
    assert response.status_code == 400
    assert client.runner.calls == []


# ---- copying the alert to the other accounts' bots -------------------------------------------


@pytest.fixture
def copies(monkeypatch):
    """Targets configured, and the copy run in-line so the test sees what was sent."""
    monkeypatch.setenv(tv.FORWARD_URLS_ENV, "http://127.0.0.1:8002/a,http://127.0.0.1:8003/a")
    sent: list[tuple[str, bytes]] = []
    monkeypatch.setattr(
        tv, "_send_copy", lambda url, body, timeout: sent.append((url, body)) or 200
    )
    monkeypatch.setattr(
        tv, "_start_forward", lambda targets, body, signal: tv._forward(targets, body, signal)
    )
    return sent


def test_an_accepted_alert_is_copied_to_every_other_account(client, copies) -> None:
    response = _post(client, secret=SECRET, signal="BUY")
    assert response.json()["status"] == "accepted"
    assert sorted(url for url, _ in copies) == [
        "http://127.0.0.1:8002/a",
        "http://127.0.0.1:8003/a",
    ]
    assert all(b"BUY" in body for _, body in copies)


def test_the_copy_happens_even_when_this_bot_cannot_trade(client, copies) -> None:
    client.app.state.tai_demo_runtime = None
    assert _post(client, secret=SECRET, signal="BUY").status_code == 503
    assert len(copies) == 2


def test_a_stale_or_duplicate_alert_here_is_still_judged_by_the_other_bots(client, copies) -> None:
    client.clock["now"] = datetime(2026, 10, 28, 20, 13, 58, tzinfo=UTC)
    assert _post(client, secret=SECRET, signal="SELL").json()["status"] == "stale"
    assert len(copies) == 2


def test_unauthenticated_and_non_entry_alerts_are_never_copied(client, copies) -> None:
    assert _post(client, secret="nope", signal="BUY").status_code == 403
    assert _post(client, signal="BUY").status_code == 403
    assert _post(client, secret=SECRET, signal="TP1").json()["status"] == "ignored"
    assert copies == []


def test_an_alert_that_arrives_as_a_copy_is_not_copied_again(client, copies) -> None:
    response = client.post(
        "/webhooks/tradingview",
        json={"secret": SECRET, "signal": "BUY"},
        headers={tv.FORWARD_HEADER: "1"},
    )
    assert response.json()["status"] == "accepted"
    assert copies == []


def test_the_reply_to_tradingview_is_unchanged_when_copying_breaks(client, monkeypatch) -> None:
    monkeypatch.setenv(tv.FORWARD_URLS_ENV, "http://127.0.0.1:8002/a")

    def boom(targets, body, signal):
        raise RuntimeError("copy machinery broken")

    monkeypatch.setattr(tv, "_start_forward", boom)
    response = _post(client, secret=SECRET, signal="BUY")
    assert response.json()["status"] == "accepted"
    assert client.runner.calls == [Direction.BUY]


def test_explicit_htf_snapshot_is_forwarded_without_invention(client) -> None:
    snapshot = {
        "timeframe": "18",
        "bar_open_time": "2026-12-24T06:00:00+00:00",
        "bar_closed": False,
        "bar_state": "forming",
        "ha_open": "100.1",
        "ha_close": "100.4",
        "ema_value": "99.8",
        "ema_period": 200,
        "refresh_ready": True,
        "source": "alert_payload",
        "missing_fields": [],
    }
    response = _post(client, secret=SECRET, signal="BUY", htf_snapshot=snapshot)
    assert response.json()["status"] == "accepted"
    assert client.runner.plans[0]["htf_snapshot"] == {
        **snapshot,
        "captured_at": "2026-10-28T20:12:04+00:00",
    }


def test_missing_htf_snapshot_is_passed_as_none(client) -> None:
    assert _post(client, secret=SECRET, signal="BUY").json()["status"] == "accepted"
    assert client.runner.plans[0]["htf_snapshot"] is None
