from __future__ import annotations

import logging

import pytest

import trader.channels.telegram as telegram_module
from trader.channels.telegram import (
    Alert,
    AlertLimiter,
    NonceStore,
    TelegramBotTransport,
    TelegramChannel,
)
from trader.execution.control import ControlMode


class FakeTransport:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str, object]] = []
        self.photos: list[tuple[str, bytes, str]] = []
        self.callbacks: list[tuple[str, str]] = []
        self.updates: list[dict[str, object]] = []
        self.fail = False

    def get_updates(self, offset: int | None, timeout: int):
        return self.updates

    def send_message(self, chat_id: str, text: str, *, reply_markup=None) -> None:
        if self.fail:
            raise RuntimeError("delivery failed")
        self.messages.append((chat_id, text, reply_markup))

    def send_photo(self, chat_id: str, photo: bytes, *, caption: str = "") -> None:
        self.photos.append((chat_id, photo, caption))

    def answer_callback(self, callback_id: str, text: str = "") -> None:
        self.callbacks.append((callback_id, text))


class FakeWriter:
    def __init__(self, mode: ControlMode = ControlMode.RUN) -> None:
        self.mode = mode
        self.set_modes: list[ControlMode] = []

    def set(self, mode: ControlMode) -> None:
        self.mode = mode
        self.set_modes.append(mode)


class FakeAudit:
    def __init__(self) -> None:
        self.events = []

    def append(self, event) -> None:
        self.events.append(event)


def make_channel(transport: FakeTransport, **kwargs) -> tuple[TelegramChannel, FakeWriter]:
    writer = kwargs.pop("control_writer", FakeWriter())
    channel = TelegramChannel(transport, ["owner"], control_writer=writer, **kwargs)
    return channel, writer


def callback_update(nonce: str, action: str = "confirm_resume") -> dict[str, object]:
    return {
        "callback_query": {
            "id": "callback-1",
            "data": f"{action}:{nonce}",
            "message": {"chat": {"id": "owner"}},
        }
    }


def test_constructor_requires_control_writer() -> None:
    with pytest.raises(ValueError, match="control writer"):
        TelegramChannel(FakeTransport(), ["owner"])


def test_non_owner_message_and_callback_are_ignored() -> None:
    transport = FakeTransport()
    channel, _ = make_channel(transport)
    channel.handle_message("intruder", "/pause")
    channel.handle_update(
        {
            "callback_query": {
                "id": "callback-1",
                "data": "confirm_resume:any",
                "message": {"chat": {"id": "intruder"}},
            }
        }
    )
    assert transport.messages == []
    assert transport.callbacks == []


@pytest.mark.parametrize(
    ("command", "mode"),
    [("/pause", ControlMode.PAUSE), ("/stop", ControlMode.PAUSE), ("/kill", ControlMode.KILL)],
)
def test_safe_control_commands_write_and_audit(command: str, mode: ControlMode) -> None:
    transport = FakeTransport()
    audit = FakeAudit()
    channel, writer = make_channel(transport, audit=audit)
    channel.handle_message("owner", command)
    assert writer.set_modes == [mode]
    assert transport.messages[-1][1].endswith(f"{mode.value}.")
    assert audit.events[-1].event_type == f"telegram_{command}"


def test_flatten_exception_keeps_execution_halted() -> None:
    transport = FakeTransport()
    audit = FakeAudit()

    def flatten() -> bool:
        raise RuntimeError("broker unavailable")

    channel, writer = make_channel(transport, flatten=flatten, audit=audit)
    channel.handle_message("owner", "/stop")
    assert writer.mode is ControlMode.PAUSE
    assert "incomplete" in transport.messages[-1][1]
    assert audit.events[-1].event_type == "telegram_/stop"


def test_data_commands_route_through_render() -> None:
    transport = FakeTransport()
    calls: list[tuple[str, str]] = []

    def render(command: str, argument: str) -> str:
        calls.append((command, argument))
        return "rendered"

    channel, _ = make_channel(transport, render=render)
    for command in ("/status", "/positions", "/pnl", "/risk", "/report daily", "/chart US100 1m"):
        channel.handle_message("owner", command)
    assert calls == [
        ("/status", ""),
        ("/positions", ""),
        ("/pnl", ""),
        ("/risk", ""),
        ("/report", "daily"),
        ("/chart", "US100 1m"),
    ]
    assert len(transport.messages) == len(calls)


def test_trades_accepts_an_optional_bounded_count() -> None:
    transport = FakeTransport()
    calls: list[tuple[str, str]] = []

    def render(command: str, argument: str) -> str:
        calls.append((command, argument))
        return "rendered"

    channel, _ = make_channel(transport, render=render)
    channel.handle_message("owner", "/trades 5")
    channel.handle_message("owner", "/trades history 12")
    assert calls == [("/trades", "5"), ("/trades", "history 12")]


def test_chart_command_renders_and_sends_png() -> None:
    transport = FakeTransport()
    calls: list[tuple[str, str]] = []

    def render_chart(command: str, argument: str) -> bytes:
        calls.append((command, argument))
        return b"fake-png"

    channel, _ = make_channel(transport, render_chart=render_chart)
    channel.handle_message("owner", "/chart US100 1m")
    assert calls == [("/chart", "US100 1m")]
    assert transport.photos == [("owner", b"fake-png", "Chart: US100 1m")]
    assert transport.messages == []


def test_chart_renderer_failure_is_safe() -> None:
    transport = FakeTransport()

    def render_chart(command: str, argument: str) -> bytes:
        raise RuntimeError("plot failed")

    channel, _ = make_channel(transport, render_chart=render_chart)
    channel.handle_message("owner", "/chart US100")
    assert transport.photos == []
    assert transport.messages[-1][1] == "Chart is unavailable right now."


def test_resume_requires_readable_mode_and_explicit_authorization() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(transport)
    channel.handle_message("owner", "/resume")
    assert "cannot be read" in transport.messages[-1][1]
    assert writer.set_modes == []


def test_resume_is_rejected_clearly_while_a_worker_is_starting() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(
        transport,
        current_mode=lambda: ControlMode.PAUSE,
        authorize_resume=lambda: True,
        account_ready=lambda _account: False,
    )
    channel.handle_message("owner", "/resume")
    assert "starting/reconciling" in transport.messages[-1][1]
    assert "not applied" in transport.messages[-1][1]
    assert writer.set_modes == []

    transport = FakeTransport()
    channel, writer = make_channel(transport, current_mode=lambda: ControlMode.PAUSE)
    channel.handle_message("owner", "/resume")
    markup = transport.messages[-1][2]
    nonce = markup["inline_keyboard"][0][0]["callback_data"].split(":", 1)[1]
    channel.handle_update(callback_update(nonce))
    assert transport.callbacks[-1][1] == "Owner authorization failed"
    assert writer.set_modes == []


def test_kill_is_not_resumable_and_unreadable_mode_fails_closed() -> None:
    for current_mode in (lambda: ControlMode.KILL, lambda: (_ for _ in ()).throw(RuntimeError())):
        transport = FakeTransport()
        channel, writer = make_channel(
            transport, current_mode=current_mode, authorize_resume=lambda: True
        )
        channel.handle_message("owner", "/resume")
        assert "Resume unavailable" in transport.messages[-1][1]
        assert writer.set_modes == []


def test_cancel_consumes_nonce() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(
        transport, current_mode=lambda: ControlMode.PAUSE, authorize_resume=lambda: True
    )
    channel.handle_message("owner", "/resume")
    markup = transport.messages[-1][2]
    nonce = markup["inline_keyboard"][0][1]["callback_data"].split(":", 1)[1]
    channel.handle_update(callback_update(nonce, "cancel"))
    channel.handle_update(callback_update(nonce))
    assert transport.callbacks[0][1] == "Cancelled"
    assert "Expired" in transport.callbacks[-1][1]
    assert writer.set_modes == []


def test_nonce_expiry_and_issue_pruning() -> None:
    now = [0.0]
    store = NonceStore(ttl_seconds=1, clock=lambda: now[0])
    first = store.issue("resume")
    now[0] = 2.0
    second = store.issue("resume")
    assert not store.consume(first, "resume")
    assert store.consume(second, "resume")


def test_alert_limiter_and_delivery_retry() -> None:
    now = [0.0]
    limiter = AlertLimiter(interval_seconds=10, clock=lambda: now[0])
    assert limiter.allow("x")
    assert not limiter.allow("x")
    now[0] = 11
    assert limiter.allow("x")

    transport = FakeTransport()
    channel, _ = make_channel(transport)
    transport.fail = True
    assert channel.send_alert(Alert("down", "broker down"))
    assert transport.messages == []
    transport.fail = False
    channel.flush()
    assert transport.messages[-1][1] == "broker down"


def test_worker_flush_with_retry_delivers_after_transient_failure() -> None:
    class FlakyTransport(FakeTransport):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def send_message(self, chat_id: str, text: str, *, reply_markup=None) -> None:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("ConnectError")
            super().send_message(chat_id, text, reply_markup=reply_markup)

    transport = FlakyTransport()
    channel, _ = make_channel(transport)
    assert channel.send_alert(Alert("cycle", "entry"))
    sleeps: list[float] = []

    assert channel.flush_with_retry(attempts=3, backoff_seconds=(0.25,), sleep=sleeps.append)
    assert transport.calls == 2
    assert [item[1] for item in transport.messages] == ["entry"]
    assert sleeps == [0.25]


def _result_alert(*, account: str = "01 Main Account", deals=("deal-a",)) -> Alert:
    return Alert(
        "result-alert",
        f"Account: {account}\nRESULT US100: WIN +$1.00\nDeal: {deals[0]}",
        metadata={
            "cycle_id": "tai-tv-20261223T020000-US100",
            "deal_ids": deals,
            "close_reason": "take profit",
            "leg_reasons": ("take profit",) * len(deals),
            "closed_at_utc": "2026-12-23T02:01:00+00:00",
        },
    )


def _delivery_events(audit: FakeAudit) -> list[object]:
    return [item for item in audit.events if item.event_type == "telegram_trade_alert_delivery"]


def test_result_delivery_success_writes_one_complete_row() -> None:
    transport = FakeTransport()
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit)
    assert channel.send_alert(_result_alert())
    channel.flush()
    event = _delivery_events(audit)[0]
    assert event.payload["status"] == "delivered"
    assert event.payload["attempt_no"] == 1
    assert event.payload["cycle_id"].startswith("tai-tv-")
    assert event.payload["deal_ids"] == ["deal-a"]
    assert event.payload["latency_ms"] >= 0
    assert event.payload["channel"] == "telegram"
    assert event.payload["close_reason"] == "take profit"
    assert event.payload["leg_reasons"] == ["take profit"]
    assert event.payload["closed_at_utc"] == "2026-12-23T02:01:00+00:00"


def test_result_delivery_failure_is_redacted() -> None:
    transport = FakeTransport()
    transport.fail = True
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit)
    channel.send_alert(_result_alert())
    channel.flush()
    event = _delivery_events(audit)[0]
    assert event.payload["status"] == "failed"
    assert event.payload["error_class"] == "RuntimeError"
    assert "delivery failed" not in str(event.payload)
    assert "owner" not in str(event.payload)


def test_disabled_result_delivery_records_without_network_call() -> None:
    transport = FakeTransport()
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit, enabled=False)
    assert not channel.send_alert(_result_alert())
    assert transport.messages == []
    assert _delivery_events(audit)[0].payload["status"] == "disabled"


def test_duplicate_result_is_recorded_and_not_sent_twice() -> None:
    transport = FakeTransport()
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit)
    assert channel.send_alert(_result_alert())
    assert not channel.send_alert(_result_alert())
    channel.flush()
    assert len(transport.messages) == 1
    assert {event.payload["status"] for event in _delivery_events(audit)} == {
        "delivered",
        "skipped_duplicate",
    }


def test_result_retry_appends_attempt_without_overwriting_failure() -> None:
    transport = FakeTransport()
    transport.fail = True
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit)
    channel.send_alert(_result_alert())
    channel.flush()
    transport.fail = False
    channel.flush()
    events = _delivery_events(audit)
    assert [event.payload["status"] for event in events] == ["failed", "delivered"]
    assert [event.payload["attempt_no"] for event in events] == [1, 2]


def test_result_delivery_keeps_accounts_and_sibling_deals_separate() -> None:
    transport = FakeTransport()
    audit = FakeAudit()
    channel, _ = make_channel(transport, audit=audit)
    channel.send_alert(
        _result_alert(account="01 Main Account", deals=("deal-a", "deal-b", "deal-c"))
    )
    channel.send_alert(
        Alert(
            "result-alert-02",
            "Account: 02 Demo\nRESULT US100: WIN +$2.00\nDeals: deal-x, deal-y, deal-z",
            metadata={
                "cycle_id": "tai-tv-20261223T020100-US100",
                "deal_ids": ("deal-x", "deal-y", "deal-z"),
            },
        )
    )
    channel.flush()
    rows = _delivery_events(audit)
    assert {row.payload["account_label"] for row in rows} == {"01 Main Account", "02 Demo"}
    assert {tuple(row.payload["deal_ids"]) for row in rows} == {
        ("deal-a", "deal-b", "deal-c"),
        ("deal-x", "deal-y", "deal-z"),
    }


def test_result_rows_survive_channel_restart_in_durable_audit_writer() -> None:
    from sqlalchemy import create_engine, select

    from trader.core.audit import SqlAuditWriter
    from trader.core.db import metadata, tables

    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    first, _ = make_channel(FakeTransport(), audit=writer)
    first.send_alert(_result_alert())
    first.flush()
    second, _ = make_channel(FakeTransport(), audit=writer)
    # A new channel instance cannot erase the append-only audit row.
    with engine.connect() as connection:
        rows = connection.execute(
            select(tables["audit_log"].c.event_type).where(
                tables["audit_log"].c.event_type == "telegram_trade_alert_delivery"
            )
        ).all()
    assert len(rows) == 1
    assert second is not first


def test_transport_sanitizes_token_errors_and_logs(monkeypatch, caplog) -> None:
    token = "123:secret-token"

    def fail(*args, **kwargs):
        raise RuntimeError(f"request URL leaked {token}")

    import httpx

    monkeypatch.setattr(httpx, "post", fail)
    transport = TelegramBotTransport(token)
    with caplog.at_level(logging.INFO):
        with pytest.raises(RuntimeError, match="Telegram API request failed") as exc_info:
            transport.get_updates(None, 1)
    assert token not in str(exc_info.value)
    assert token not in caplog.text


def test_transport_logs_status_and_telegram_error_code_without_url(monkeypatch, caplog) -> None:
    token = "123:secret-token"

    class Response:
        status_code = 429

        @staticmethod
        def json():
            return {"ok": False, "error_code": 429, "description": "Too Many Requests"}

    import httpx

    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: Response())
    transport = TelegramBotTransport(token)
    with caplog.at_level(logging.WARNING):
        with pytest.raises(RuntimeError, match="Telegram API request failed"):
            transport.get_updates(None, 1)

    assert "status=429" in caplog.text
    assert "telegram_error_code=429" in caplog.text
    assert token not in caplog.text
    assert "api.telegram.org" not in caplog.text


def test_poll_failures_back_off_and_reset(monkeypatch) -> None:
    channel, _ = make_channel(FakeTransport())
    calls = [0]
    delays: list[float] = []

    def poll_once(*, timeout: int) -> int:
        del timeout
        calls[0] += 1
        if calls[0] <= 3:
            raise RuntimeError("poll failed")
        return 0

    monkeypatch.setattr(channel, "poll_once", poll_once)
    monkeypatch.setattr(telegram_module.time, "sleep", delays.append)

    channel.run(stop=lambda: calls[0] >= 4)

    assert delays == [1.0, 2.0, 4.0]


def test_alerts_with_distinct_keys_are_not_throttled_together() -> None:
    from trader.channels.telegram import Alert, AlertLimiter

    limiter = AlertLimiter(interval_seconds=300.0, clock=lambda: 1000.0)
    assert limiter.allow("tai_demo:1")
    assert limiter.allow("tai_demo:2")  # a second message in the same second still goes out
    assert not limiter.allow("tai_demo:1")
    assert Alert("k", "text").text == "text"


_TOTP_SECRET = "JBSWY3DPEHPK3PXP"


def _totp_now(offset: int = 0) -> str:
    import base64
    import hashlib
    import hmac
    import struct
    import time

    key = base64.b32decode(_TOTP_SECRET)
    step = int(time.time() // 30) + offset
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    start = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[start : start + 4])[0] & 0x7FFFFFFF
    return f"{value % 1_000_000:06d}"


def _confirm_resume_with_totp(transport, channel) -> None:
    channel.handle_message("owner", "/resume")
    markup = transport.messages[-1][2]
    nonce = markup["inline_keyboard"][0][0]["callback_data"].split(":", 1)[1]
    channel.handle_update(callback_update(nonce))


def test_resume_asks_for_the_authenticator_code_and_resumes_on_a_good_one() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(
        transport,
        current_mode=lambda: ControlMode.PAUSE,
        resume_totp_secret=_TOTP_SECRET,
    )
    _confirm_resume_with_totp(transport, channel)
    assert "6-digit code" in transport.messages[-1][1]
    assert writer.set_modes == []
    channel.handle_message("owner", _totp_now())
    assert writer.set_modes == [ControlMode.RESUME]
    assert "Resume requested" in transport.messages[-1][1]


def test_wrong_code_is_refused_three_times_then_the_request_closes() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(
        transport,
        current_mode=lambda: ControlMode.PAUSE,
        resume_totp_secret=_TOTP_SECRET,
    )
    _confirm_resume_with_totp(transport, channel)
    for _ in range(3):
        channel.handle_message("owner", "000000" if _totp_now() != "000000" else "111111")
    assert "three times" in transport.messages[-1][1]
    channel.handle_message("owner", _totp_now())
    assert writer.set_modes == []


def test_a_used_code_cannot_resume_twice() -> None:
    transport = FakeTransport()
    channel, writer = make_channel(
        transport,
        current_mode=lambda: ControlMode.PAUSE,
        resume_totp_secret=_TOTP_SECRET,
    )
    code = _totp_now()
    _confirm_resume_with_totp(transport, channel)
    channel.handle_message("owner", code)
    assert writer.set_modes == [ControlMode.RESUME]
    _confirm_resume_with_totp(transport, channel)
    channel.handle_message("owner", code)
    assert writer.set_modes == [ControlMode.RESUME]


def test_risk_override_requires_totp_and_calls_bounded_handler() -> None:
    transport = FakeTransport()
    calls: list[tuple[str | None, bool]] = []

    def override(account: str | None, enabled: bool) -> str:
        calls.append((account, enabled))
        return "override enabled"

    channel, _ = make_channel(
        transport,
        risk_override_handler=override,
        resume_totp_secret=_TOTP_SECRET,
    )
    channel.handle_message("owner", "/risk_override")
    markup = transport.messages[-1][2]
    nonce = markup["inline_keyboard"][0][0]["callback_data"].split(":", 1)[1]
    channel.handle_update(callback_update(nonce, action="confirm_risk_override"))
    channel.handle_message("owner", _totp_now())
    assert calls == [(None, True)]
    assert transport.messages[-1][1] == "override enabled"


def test_published_menu_lists_every_owner_command_including_resume() -> None:
    from trader.api.app import TELEGRAM_MENU

    names = {item["command"] for item in TELEGRAM_MENU}
    assert {
        "resume",
        "pause",
        "kill",
        "stop",
        "status",
        "pnl",
        "positions",
        "risk_override",
        "risk_override_off",
    } <= names
    assert all("/" + name in TelegramChannel.COMMANDS for name in names if name != "help")
    assert all(0 < len(item["description"]) <= 256 for item in TELEGRAM_MENU)


def test_feed_warnings_are_muted_only_with_fresh_closed_market_evidence(
    tmp_path, monkeypatch
) -> None:
    import json
    from datetime import UTC, datetime, timedelta

    from trader.channels.telegram import _closed_market_feed_warning

    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path))
    warning = "Tai feed stale: no new closed minute for 5 minutes"
    assert _closed_market_feed_warning(warning) is False  # no status file: never muted
    status = tmp_path / "data" / "recorder-status.json"
    status.parent.mkdir()

    def write(expected_open, age_seconds):
        stamp = (datetime.now(UTC) - timedelta(seconds=age_seconds)).isoformat()
        status.write_text(json.dumps({"expected_open": expected_open, "last_liveness_at": stamp}))

    write(False, 30)
    assert _closed_market_feed_warning(warning) is True
    assert _closed_market_feed_warning("entry SELL US100") is False  # other text never muted
    write(False, 600)
    assert _closed_market_feed_warning(warning) is False  # old evidence
    write(True, 30)
    assert _closed_market_feed_warning(warning) is False  # market expected open


def test_trades_command_offers_choice_then_answers() -> None:
    sent: list[tuple[str, object]] = []

    class Transport:
        def send_message(self, chat_id, text, *, reply_markup=None):
            sent.append((text, reply_markup))

        def send_photo(self, chat_id, photo, *, caption=""):
            pass

        def answer_callback(self, callback_id, text=""):
            pass

    channel = TelegramChannel(
        Transport(),
        ["1"],
        control_writer=FakeWriter(),
        render=lambda command, argument: f"{command}|{argument}",
    )
    channel.handle_message("1", "/trades")
    assert sent[-1][0] == "Which would you like to see?"
    assert sent[-1][1] is not None
    channel.handle_update(
        {"callback_query": {"id": "c", "data": "trades_history", "message": {"chat": {"id": 1}}}}
    )
    assert sent[-1][0] == "/trades|history"
    channel.handle_message("1", "/trades open")
    assert sent[-1][0] == "/positions|"


def test_report_command_offers_period_choice_then_answers() -> None:
    sent: list[tuple[str, object]] = []

    class Transport:
        def send_message(self, chat_id, text, *, reply_markup=None):
            sent.append((text, reply_markup))

        def send_photo(self, chat_id, photo, *, caption=""):
            pass

        def answer_callback(self, callback_id, text=""):
            pass

    channel = TelegramChannel(
        Transport(),
        ["1"],
        control_writer=FakeWriter(),
        render=lambda command, argument: f"{command}|{argument}",
    )
    channel.handle_message("1", "/report")
    assert sent[-1][0] == "Which report would you like to see?"
    markup = sent[-1][1]
    assert markup is not None
    assert [button["callback_data"] for button in markup["inline_keyboard"][0]] == [
        "report_daily",
        "report_weekly",
        "report_monthly",
    ]
    channel.handle_update(
        {"callback_query": {"id": "c", "data": "report_weekly", "message": {"chat": {"id": 1}}}}
    )
    assert sent[-1][0] == "/report|weekly"
    channel.handle_message("1", "/report monthly")
    assert sent[-1][0] == "/report|monthly"
