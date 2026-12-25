from __future__ import annotations

from datetime import UTC, datetime

from scripts.export_trade_retention import _payload_is_refusal, account_two_url, parse_time


def test_parse_time_normalises_to_utc() -> None:
    assert parse_time("2026-12-22T04:06:00Z") == datetime(2026, 12, 22, 4, 6, tzinfo=UTC)


def test_account_two_url_preserves_host_and_replaces_database() -> None:
    assert account_two_url("postgresql+psycopg://trader:pw@db:5432/trader") == (
        "postgresql+psycopg://trader:pw@db:5432/trader_02"
    )


def test_refusal_filter_keeps_veto_and_rejected_risk_only() -> None:
    assert _payload_is_refusal("guardian_veto", {})
    assert _payload_is_refusal("risk.decision", {"decision": "refused"})
    assert not _payload_is_refusal("risk.decision", {"decision": "accepted"})
