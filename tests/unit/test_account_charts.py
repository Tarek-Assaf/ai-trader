"""An account chart is drawn by that account's own worker, or not at all."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from trader.api import account_proxy as ap

PNG = b"\x89PNG\r\n\x1a\nworker"


def _render(argument: str, asks: list, answer: bytes | None = PNG, extra=("02",)) -> bytes:
    def ask(number: str, rest: str) -> bytes | None:
        asks.append((number, rest))
        return answer

    return ap.render_chart_for_accounts(
        argument,
        local=lambda rest: f"main:{rest}".encode(),
        workers=lambda: dict.fromkeys(extra, "Second"),
        ask=ask,
    )


def test_the_named_account_is_drawn_by_its_worker() -> None:
    asks: list = []
    assert _render("02 gold", asks) == PNG
    assert asks == [("02", "gold")]


@pytest.mark.parametrize(("argument", "drawn"), [("", b"main:"), ("01 gold", b"main:gold")])
def test_the_main_account_stays_local(argument: str, drawn: bytes) -> None:
    asks: list = []
    assert _render(argument, asks) == drawn
    assert asks == []


@pytest.mark.parametrize(("argument", "answer"), [("07", PNG), ("02", None)])
def test_unknown_or_silent_accounts_never_get_the_main_chart(argument, answer) -> None:
    with pytest.raises(RuntimeError):
        _render(argument, [], answer)


def test_chart_endpoint_serves_loopback_callers_only() -> None:
    app = FastAPI()
    app.include_router(ap.router)
    app.state.local_chart_renderer = lambda argument: PNG
    local = TestClient(app, client=("127.0.0.1", 5000))
    response = local.post("/internal/chart", json={"argument": ""})
    assert response.status_code == 200
    assert response.content == PNG
    forwarded = local.post("/internal/chart", json={}, headers={"X-Forwarded-For": "1.2.3.4"})
    assert forwarded.status_code == 404
    remote = TestClient(app, client=("10.0.0.9", 5000))
    assert remote.post("/internal/chart", json={}).status_code == 404
    app.state.local_chart_renderer = None
    assert local.post("/internal/chart", json={}).status_code == 404
