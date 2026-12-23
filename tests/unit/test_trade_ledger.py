from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, select

from trader.core.audit import AuditEvent, SqlAuditWriter
from trader.core.db import metadata, tables
from trader.reports.trade_ledger import (
    ClosedLeg,
    ClosedTradeSync,
    TradeLedger,
    closing_reason,
    money,
    parse_transactions,
    result_summary_text,
    result_text,
)
from trader.reports.trade_retention import TradeRetentionStore

NOW = datetime(2026, 10, 29, 15, 40, tzinfo=UTC)
ROWS = [
    {
        "dateUtc": "2026-10-29T15:30:28.441",
        "instrumentName": "US100",
        "transactionType": "TRADE",
        "note": "Trade closed",
        "reference": "142966855442902",
        "size": "-11.79",
        "currency": "USD",
        "dealId": "deal-b",
    },
    {
        "dateUtc": "2026-10-29T12:28:08.596",
        "instrumentName": "US100",
        "transactionType": "TRADE",
        "note": "Trade closed",
        "reference": "142955384107269",
        "size": "-2.41",
        "currency": "USD",
        "dealId": "deal-a",
    },
    {"transactionType": "DEPOSIT", "note": "Deposit", "size": "100"},
    {"transactionType": "TRADE", "note": "Trade opened", "reference": "x", "size": "0"},
    {"transactionType": "TRADE", "note": "Trade closed", "size": "bad"},
]


class FakeClient:
    def __init__(self, rows, activities=()):
        self.rows, self.activities, self.calls = rows, list(activities), 0

    @staticmethod
    def _timestamp(value):
        return value.strftime("%Y-%m-%dT%H:%M:%S")

    def _request_trading(self, method, path, **kwargs):
        self.calls += 1
        self.params = kwargs.get("params")
        assert path == "history/transactions"
        return {"transactions": self.rows}

    def get_activity(self, start, end):
        return self.activities


def _ledger():
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    return TradeLedger(engine, writer), writer


def test_cycle_lookup_is_cached_before_result_alert_delivery() -> None:
    ledger, writer = _ledger()
    writer.append(
        AuditEvent(
            "entry",
            {"event": "entry", "deal_id": "deal-cycle", "cycle_id": "cycle-1"},
        )
    )
    calls = 0
    original = ledger._events

    def tracked(event_type: str, limit: int = 1000):
        nonlocal calls
        calls += 1
        return original(event_type, limit)

    ledger._events = tracked
    assert ledger.cycle_id_for_deals(("deal-cycle",)) == "cycle-1"
    assert ledger.cycle_id_for_deals(("deal-cycle",)) == "cycle-1"
    assert calls == 1


def test_cycle_lookup_finds_entries_written_after_first_lookup() -> None:
    ledger, writer = _ledger()
    writer.append(
        AuditEvent("entry", {"event": "entry", "deal_id": "deal-a", "cycle_id": "cycle-a"})
    )
    assert ledger.cycle_id_for_deals(("deal-a",)) == "cycle-a"
    writer.append(
        AuditEvent("entry", {"event": "entry", "deal_id": "deal-b", "cycle_id": "cycle-b"})
    )
    assert ledger.cycle_id_for_deals(("deal-b",)) == "cycle-b"


def test_parse_keeps_only_closed_trade_lines_with_real_results() -> None:
    legs = parse_transactions(ROWS)
    assert [(leg.deal_id, leg.pnl) for leg in legs] == [
        ("deal-b", Decimal("-11.79")),
        ("deal-a", Decimal("-2.41")),
    ]
    assert legs[0].closed_at == datetime(2026, 10, 29, 15, 30, 28, 441000, tzinfo=UTC)


def test_reason_comes_from_the_nearest_activity_for_the_same_deal() -> None:
    leg = parse_transactions(ROWS)[0]
    acts = [
        {"dealId": "deal-b", "dateUTC": "2026-10-29T12:00:00.000", "source": "USER"},
        {"dealId": "deal-b", "dateUTC": "2026-10-29T15:30:27.000", "source": "SL"},
        {"dealId": "other", "dateUTC": "2026-10-29T15:30:28.000", "source": "TP"},
    ]
    assert closing_reason(leg, acts) == "stop loss"
    assert closing_reason(leg, acts[:1]) == ""


def test_money_and_result_text_layout() -> None:
    assert money(Decimal("-2.4")) == "-$2.40"
    assert money(Decimal("3")) == "+$3.00"
    text = result_text(parse_transactions(ROWS)[0], "stop loss", Decimal("-14.20"))
    lines = text.splitlines()
    assert lines[0] == "RESULT US100: LOSS -$11.79"
    assert "Time: 29 Oct 18:30 (Riyadh)" in lines
    assert "Closed by: stop loss" in lines
    assert "Today so far: -$14.20" in lines


def test_result_summary_aggregates_legs_and_labels_account() -> None:
    legs = [
        ClosedLeg("r1", "d1", NOW - timedelta(seconds=30), "US100", Decimal("-0.71"), "USD"),
        ClosedLeg("r2", "d2", NOW - timedelta(seconds=29), "US100", Decimal("-0.52"), "USD"),
        ClosedLeg("r3", "d3", NOW - timedelta(seconds=28), "US100", Decimal("-0.52"), "USD"),
    ]
    text = result_summary_text(
        legs,
        "stop loss",
        Decimal("-1.75"),
        account_label="02 Abody's Account",
    )
    assert text.splitlines()[0] == "Account: 02 Abody's Account"
    assert "RESULT US100: LOSS -$1.75" in text
    assert "Closed legs: 3" in text


def test_sync_stores_once_alerts_only_fresh_trades_and_survives_restarts() -> None:
    ledger, _writer = _ledger()
    alerts: list[str] = []
    client = FakeClient(
        ROWS, [{"dealId": "deal-b", "dateUTC": "2026-10-29T15:30:27.000", "source": "SL"}]
    )
    sync = ClosedTradeSync(client, ledger, alerts.append, now=lambda: NOW)
    assert sync.poll() == 2
    assert len(alerts) == 1  # only the trade closed 10 minutes ago, not the 3-hour-old one
    assert "LOSS -$11.79" in alerts[0] and "stop loss" in alerts[0]
    assert sync.poll() == 0
    again = ClosedTradeSync(client, ledger, alerts.append, now=lambda: NOW)
    assert again.poll() == 0 and len(alerts) == 1


def test_sync_aggregates_three_leg_close_into_one_account_labeled_alert() -> None:
    rows = [
        {
            "dateUtc": "2026-10-29T15:39:30.000",
            "instrumentName": "US100",
            "transactionType": "TRADE",
            "note": "Trade closed",
            "reference": "leg-1",
            "size": "-0.71",
            "currency": "USD",
            "dealId": "deal-1",
        },
        {
            "dateUtc": "2026-10-29T15:39:31.000",
            "instrumentName": "US100",
            "transactionType": "TRADE",
            "note": "Trade closed",
            "reference": "leg-2",
            "size": "-0.52",
            "currency": "USD",
            "dealId": "deal-2",
        },
        {
            "dateUtc": "2026-10-29T15:39:32.000",
            "instrumentName": "US100",
            "transactionType": "TRADE",
            "note": "Trade closed",
            "reference": "leg-3",
            "size": "-0.52",
            "currency": "USD",
            "dealId": "deal-3",
        },
    ]
    ledger, _writer = _ledger()
    alerts: list[str] = []
    client = FakeClient(
        rows,
        [
            {"dealId": deal, "dateUTC": "2026-10-29T15:39:32.000", "source": "SL"}
            for deal in ("deal-1", "deal-2", "deal-3")
        ],
    )
    sync = ClosedTradeSync(
        client,
        ledger,
        alerts.append,
        now=lambda: NOW,
        account_label="02 Abody's Account",
    )
    assert sync.poll() == 3
    assert len(alerts) == 1
    assert "Account: 02 Abody's Account" in alerts[0]
    assert "RESULT US100: LOSS -$1.75" in alerts[0]
    assert "Closed legs: 3" in alerts[0]


def test_r_multiples_sum_partials_per_deal_and_use_the_entry_risk() -> None:
    ledger, writer = _ledger()
    writer.append(AuditEvent("entry", {"event": "entry", "deal_id": "deal-b", "one_r_value": "10"}))
    ClosedTradeSync(FakeClient(ROWS), ledger, lambda _t: None, now=lambda: NOW).poll()
    items = ledger.r_multiples(NOW - timedelta(days=1))
    by_deal = {item.trade_id: item for item in items}
    assert by_deal["deal-b"].net_profit == Decimal("-11.79")
    assert by_deal["deal-b"].r_multiple == Decimal("-1.179")
    assert by_deal["deal-a"].r_multiple == Decimal(0)  # unknown risk
    assert ledger.r_multiples(NOW - timedelta(minutes=30))[0].trade_id == "deal-b"


def test_poll_asks_for_history_that_ended_a_moment_ago() -> None:
    ledger, _writer = _ledger()
    client = FakeClient(ROWS)
    ClosedTradeSync(client, ledger, lambda _t: None, now=lambda: NOW).poll()
    expected_end = (NOW - timedelta(seconds=15)).strftime("%Y-%m-%dT%H:%M:%S")
    assert client.params["to"] == expected_end


def test_result_retains_entry_snapshot_and_null_missing_candle_path() -> None:
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    writer.append(
        AuditEvent(
            "entry",
            {
                "event": "entry",
                "deal_id": "deal-retained",
                "trade_retention": {
                    "trade": {
                        "cycle_id": "cycle-retained",
                        "fill_price": "100.5",
                        "plan": {"direction": "BUY", "entry": "100.5", "targets": ["101"]},
                        "leg": 1,
                    },
                    "signal_bar": {"at": "2026-10-29T15:30:00+00:00", "close": "100"},
                    "indicators": {"atr": "1.25"},
                    # No path is available for this historical entry; keep it NULL.
                },
            },
        )
    )
    ledger = TradeLedger(engine, writer, TradeRetentionStore(engine))
    leg = ClosedLeg("ret-ref", "deal-retained", NOW, "US100", Decimal("1.50"), "USD")
    ledger.record(leg, "take profit")
    with engine.connect() as connection:
        row = (
            connection.execute(
                select(tables["trade_retention"]).where(
                    tables["trade_retention"].c.deal_id == "deal-retained"
                )
            )
            .mappings()
            .one()
        )
    assert row["cycle_id"] == "cycle-retained"
    assert row["entry_snapshot"]["signal_bar"]["close"] == "100"
    assert row["candle_path"] is None
    assert row["close_reason"] == "take profit"
    assert row["lifecycle"]["result"]["size"] is None


def test_result_retains_close_level_and_quantity_from_matching_activity() -> None:
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    writer.append(
        AuditEvent(
            "entry",
            {
                "event": "entry",
                "deal_id": "deal-activity",
                "trade_retention": {
                    "trade": {
                        "cycle_id": "cycle-activity",
                        "fill_price": "100.5",
                        "plan": {"direction": "BUY", "entry": "100.5"},
                        "leg": 1,
                    },
                    "signal_bar": {"at": "2026-10-29T15:30:00+00:00"},
                    "indicators": {},
                    "candle_path": [],
                },
            },
        )
    )
    ledger = TradeLedger(
        engine,
        writer,
        TradeRetentionStore(engine),
    )
    client = FakeClient(
        [],
        activities=[
            {
                "dealId": "deal-activity",
                "dateUTC": NOW.isoformat(),
                "source": "TP",
                "details": {"level": "101.25", "size": "0.4"},
            }
        ],
    )
    sync = ClosedTradeSync(client, ledger, lambda _message: None, now=lambda: NOW)
    # Feed the transaction through the same sync path used by the runtime.
    client.rows = [
        {
            "dateUtc": "2026-10-29T15:40:00.000",
            "instrumentName": "US100",
            "transactionType": "TRADE",
            "note": "Trade closed",
            "reference": "ref-activity",
            "size": "4.25",
            "currency": "USD",
            "dealId": "deal-activity",
        }
    ]
    assert sync.poll() == 1
    with engine.connect() as connection:
        row = (
            connection.execute(
                select(tables["trade_retention"]).where(
                    tables["trade_retention"].c.deal_id == "deal-activity"
                )
            )
            .mappings()
            .one()
        )
    assert row["close_price"] == Decimal("101.25")
    assert row["size"] == Decimal("0.4")
    assert row["lifecycle"]["result"]["close_price"] == "101.25"
    assert row["lifecycle"]["result"]["size"] == "0.4"


def test_activity_fallback_records_delayed_match_gap() -> None:
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    ledger = TradeLedger(engine, writer, TradeRetentionStore(engine))
    alerts: list[str] = []
    client = FakeClient(
        [
            {
                "dateUtc": "2026-10-29T15:40:00.000",
                "instrumentName": "US100",
                "transactionType": "TRADE",
                "note": "Trade closed",
                "reference": "ref-delayed",
                "size": "-1.25",
                "currency": "USD",
                "dealId": "deal-delayed",
            }
        ],
        [
            {
                "dealId": "deal-delayed",
                "dateUTC": (NOW - timedelta(hours=2)).isoformat(),
                "source": "SL",
                "details": {"level": "99.5", "size": "0.7"},
            }
        ],
    )
    sync = ClosedTradeSync(client, ledger, alerts.append, now=lambda: NOW)
    assert sync.poll() == 1
    with ledger._engine.connect() as connection:
        row = (
            connection.execute(
                select(tables["trade_retention"]).where(
                    tables["trade_retention"].c.deal_id == "deal-delayed"
                )
            )
            .mappings()
            .one()
        )
    assert row["close_price"] == Decimal("99.5")
    assert row["size"] == Decimal("0.7")
    assert row["lifecycle"]["result"]["activity_gap_seconds"] == 7200.0


def test_result_uses_final_non_empty_candle_path_from_close_event() -> None:
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    writer = SqlAuditWriter(engine)
    writer.append(
        AuditEvent(
            "entry",
            {
                "event": "entry",
                "deal_id": "deal-path",
                "trade_retention": {
                    "trade": {
                        "cycle_id": "cycle-path",
                        "fill_price": "100.5",
                        "plan": {"direction": "BUY", "entry": "100.5"},
                        "leg": 1,
                    },
                    "candle_path": [],
                },
            },
        )
    )
    writer.append(
        AuditEvent(
            "exit",
            {
                "event": "exit",
                "deal_id": "deal-path",
                "trade_retention": {
                    "candle_path": [
                        {"at": "2026-10-29T15:39:00+00:00", "close": "101.25", "closed": True}
                    ]
                },
            },
        )
    )
    ledger = TradeLedger(engine, writer, TradeRetentionStore(engine))
    ledger.record(
        ClosedLeg("ref-path", "deal-path", NOW, "US100", Decimal("1.50"), "USD"),
        "take profit",
    )
    with engine.connect() as connection:
        row = (
            connection.execute(
                select(tables["trade_retention"]).where(
                    tables["trade_retention"].c.deal_id == "deal-path"
                )
            )
            .mappings()
            .one()
        )
    assert row["candle_path"] == [
        {"at": "2026-10-29T15:39:00+00:00", "close": "101.25", "closed": True}
    ]
