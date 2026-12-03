"""Chat questions that name an account are answered by that account's read-only commands."""

from __future__ import annotations

import asyncio

import pytest

from trader.api import account_proxy as ap
from trader.api.app import _build_chat_router
from trader.channels.router import ChatRouter, RoutedIntent


class FakeLLM:
    def __init__(self, intent: str, **arguments: str) -> None:
        self.value = RoutedIntent(intent=intent, arguments=arguments, confidence=0.9)

    async def complete(self, role, messages, schema):
        return self.value


def _router(asks: list, controls: list | None = None, llm=None, extra=("02",)) -> ChatRouter:
    def account(command: str, argument: str) -> str:
        asks.append((command, argument))
        return f"answer {command} {argument}"

    return ChatRouter(
        llm=llm,
        control_handler=lambda c: (controls if controls is not None else []).append(c) or "done",
        command_handlers={name: lambda c: f"main {c}" for name in ("/status", "/pnl")},
        accounts=lambda: extra,
        account_handler=account,
    )


def _route(router: ChatRouter, text: str):
    return asyncio.run(router.route(text))


@pytest.mark.parametrize(
    ("text", "command"),
    [
        ("How is account 02 doing?", "/status"),
        ("how's account 2", "/status"),
        ("account 02 status", "/status"),
        ("show me positions for account 02", "/positions"),
        ("what is the P&L of account #2?", "/pnl"),
        ("account 02's risk", "/risk"),
    ],
)
def test_plain_account_questions_need_no_model(text: str, command: str) -> None:
    asks: list = []
    result = _route(_router(asks), text)
    assert asks == [(command, "02")]
    assert result.used_llm is False


def test_unknown_account_is_never_answered_with_another_accounts_numbers() -> None:
    asks: list = []
    reply = _route(_router(asks), "how is account 7 doing").reply
    assert reply == "I do not know account 07. Accounts: 01, 02."
    assert asks == []


def test_without_extra_accounts_account_01_is_the_main_account() -> None:
    asks: list = []
    assert _route(_router(asks, extra=()), "how is account 01 doing").reply == "main /status"
    assert asks == []


@pytest.mark.parametrize(
    "text",
    [
        "stop account 02",
        "kill account 02",
        "pause account 02",
        "resume account 02",
        "buy gold now on account 02",
        "close account 02",
    ],
)
def test_orders_and_control_words_are_not_treated_as_account_questions(text: str) -> None:
    asks: list = []
    controls: list = []
    _route(_router(asks, controls), text)
    assert asks == []
    assert controls == []


def test_model_path_takes_the_account_from_the_owners_words_only() -> None:
    asks: list = []
    llm = FakeLLM("query", topic="pnl", account="01")
    _route(_router(asks, llm=llm), "did we make money today on account 02")
    assert asks == [("/pnl", "02")]
    llm = FakeLLM("report_request", period="weekly")
    _route(_router(asks, llm=llm), "could I get the weekly summary for account 2")
    assert asks[-1] == ("/report", "02 weekly")


def test_two_accounts_are_declined_and_account_charts_name_the_account() -> None:
    asks: list = []
    reply = _route(_router(asks, llm=FakeLLM("query")), "compare account 01 and account 02").reply
    assert reply == "Please ask about one account at a time."
    chart = _route(_router(asks, llm=FakeLLM("chart_request")), "draw gold for account 02")
    assert chart.chart_argument == "02"
    unknown = _route(_router(asks, llm=FakeLLM("chart_request")), "draw gold for account 07")
    assert unknown.reply == "I do not know account 07. Accounts: 01, 02."
    assert unknown.chart_argument is None
    assert asks == []


def test_the_app_wires_chat_to_the_read_only_worker_call(monkeypatch) -> None:
    asked: list = []

    def render(command, argument, *, local, workers, ask=None):
        asked.append((command, argument, dict(workers())))
        return "from worker"

    monkeypatch.setattr(ap, "render_for_accounts", render)

    class Settings:
        llm_provider = "mock"
        anthropic_api_key = None

    router = _build_chat_router(
        Settings(),
        {},
        control_handler=lambda c: "done",
        command_handlers={},
        accounts=lambda: {"02": "Second"},
    )
    assert _route(router, "how is account 02 doing").reply == "from worker"
    assert asked == [("/status", "02", {"02": "Second"})]
