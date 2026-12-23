from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine, select

from trader.core.audit import AuditEvent, SqlAuditWriter
from trader.core.db import metadata, tables
from trader.reports.trade_ledger import ClosedLeg, TradeLedger
from trader.reports.trade_retention import TradeRetentionStore

NOW = datetime(2026, 12, 23, 5, 0, tzinfo=UTC)


def _ledger(
    *, account_id: str | None = "account_01", account_label: str | None = "01 Main Account"
):
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    store = TradeRetentionStore(engine, account_id=account_id, account_label=account_label)
    return engine, TradeLedger(engine, writer, store), writer


def _entry(writer: SqlAuditWriter, deal_id: str, leg: int, *, cycle: str = "cycle-a12") -> None:
    writer.append(
        AuditEvent(
            "entry",
            {
                "event": "entry",
                "deal_id": deal_id,
                "trade_retention": {
                    "trade": {
                        "cycle_id": cycle,
                        "fill_price": "100.0",
                        "plan": {"direction": "BUY", "entry": "100.0", "leg_count": 3},
                        "leg": leg,
                    }
                },
            },
        )
    )


def _row(engine, deal_id: str):
    with engine.connect() as connection:
        return (
            connection.execute(
                select(tables["trade_retention"]).where(
                    tables["trade_retention"].c.deal_id == deal_id
                )
            )
            .mappings()
            .one()
        )


def test_three_leg_fixture_retains_siblings_and_updates_missing_set() -> None:
    engine, ledger, writer = _ledger()
    for leg, deal_id in enumerate(("deal-a", "deal-b", "deal-c"), 1):
        _entry(writer, deal_id, leg)

    ledger.record(ClosedLeg("ref-a", "deal-a", NOW, "US100", Decimal("1"), "USD"), "take profit")
    result = _row(engine, "deal-a")["lifecycle"]["result"]
    assert result["account_id"] == "account_01"
    assert result["account_label"] == "01 Main Account"
    assert result["sibling_deal_ids"] == ["deal-a", "deal-b", "deal-c"]
    assert result["missing_sibling_deal_ids"] == ["deal-b", "deal-c"]
    assert result["join_status"] == "joined"

    ledger.record(ClosedLeg("ref-b", "deal-b", NOW, "US100", Decimal("2"), "USD"), "take profit")
    assert _row(engine, "deal-a")["lifecycle"]["result"]["missing_sibling_deal_ids"] == ["deal-c"]
    ledger.record(ClosedLeg("ref-c", "deal-c", NOW, "US100", Decimal("3"), "USD"), "take profit")
    assert _row(engine, "deal-a")["lifecycle"]["result"]["missing_sibling_deal_ids"] == []


def test_three_leg_fixture_retains_per_leg_close_details_across_arrival_times() -> None:
    engine, ledger, writer = _ledger()
    for leg, deal_id in enumerate(("deal-a", "deal-b", "deal-c"), 1):
        _entry(writer, deal_id, leg)

    ledger.record(
        ClosedLeg(
            "ref-a",
            "deal-a",
            NOW,
            "US100",
            Decimal("1.10"),
            "USD",
            close_price=Decimal("101.1"),
            size=Decimal("0.4"),
        ),
        "take profit",
    )
    first = _row(engine, "deal-a")["lifecycle"]["result"]["sibling_legs"]
    assert first[0]["deal_id"] == "deal-a"
    assert first[0]["close_price"] == "101.1"
    assert first[0]["size"] == "0.4"
    assert first[0]["reason"] == "take profit"
    assert first[1]["deal_id"] == "deal-b"
    assert first[1]["close_price"] is None

    ledger.record(
        ClosedLeg(
            "ref-b",
            "deal-b",
            NOW.replace(minute=NOW.minute + 1),
            "US100",
            Decimal("0.70"),
            "USD",
            close_price=Decimal("102.2"),
            size=Decimal("0.3"),
        ),
        "stop loss",
    )
    ledger.record(
        ClosedLeg(
            "ref-c",
            "deal-c",
            NOW.replace(minute=NOW.minute + 2),
            "US100",
            Decimal("1.50"),
            "USD",
            close_price=Decimal("103.3"),
            size=Decimal("0.3"),
        ),
        "take profit",
    )
    result = _row(engine, "deal-a")["lifecycle"]["result"]
    assert result["missing_sibling_deal_ids"] == []
    assert result["sibling_deal_ids"] == ["deal-a", "deal-b", "deal-c"]
    assert [
        (item["deal_id"], item["close_price"], item["size"], item["reason"])
        for item in result["sibling_legs"]
    ] == [
        ("deal-a", "101.1", "0.4", "take profit"),
        ("deal-b", "102.2", "0.3", "stop loss"),
        ("deal-c", "103.3", "0.3", "take profit"),
    ]


def test_transaction_reference_is_idempotent_in_result_events() -> None:
    engine, ledger, writer = _ledger()
    _entry(writer, "deal-idempotent", 1)
    leg = ClosedLeg("ref-same", "deal-idempotent", NOW, "US100", Decimal("1"), "USD")
    ledger.record(leg, "take profit")
    ledger.record(leg, "take profit")
    assert len(_row(engine, "deal-idempotent")["lifecycle"]["result_events"]) == 1
    assert (
        _row(engine, "deal-idempotent")["lifecycle"]["result"]["transaction_reference"]
        == "ref-same"
    )


def test_one_leg_fixture_has_one_leg_and_no_siblings() -> None:
    engine, ledger, writer = _ledger()
    writer.append(
        AuditEvent(
            "entry",
            {
                "event": "entry",
                "deal_id": "deal-single",
                "trade_retention": {
                    "trade": {
                        "cycle_id": "cycle-single",
                        "fill_price": "100.0",
                        "plan": {"direction": "BUY", "entry": "100.0"},
                        "leg": 1,
                    }
                },
            },
        )
    )
    ledger.record(
        ClosedLeg("ref-single", "deal-single", NOW, "US100", Decimal("1"), "USD"),
        "take profit",
    )
    result = _row(engine, "deal-single")["lifecycle"]["result"]
    assert result["leg_count"] == 1
    assert result["sibling_deal_ids"] == ["deal-single"]
    assert result["missing_sibling_deal_ids"] == []


def test_unknown_entry_is_explicit_and_does_not_invent_join_values() -> None:
    engine, ledger, _writer = _ledger(account_id=None, account_label=None)
    ledger.record(
        ClosedLeg("ref-unknown", "deal-unknown", NOW, "US100", Decimal("-1"), "USD"),
        "stop loss",
    )
    result = _row(engine, "deal-unknown")["lifecycle"]["result"]
    assert result["join_status"] == "unknown_entry"
    assert result["cycle_id"] is None
    assert result["account_id"] is None
    assert result["sibling_deal_ids"] == []
    assert result["missing_sibling_deal_ids"] == []
