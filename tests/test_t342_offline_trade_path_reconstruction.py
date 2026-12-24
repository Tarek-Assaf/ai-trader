import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from t342_offline_trade_path_reconstruction import Bar, compute_atr, normalise_trade, reconstruct


def _bars() -> list[Bar]:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    return [
        Bar(start + timedelta(minutes=index), 10 + index, 11 + index, 9 + index, 10 + index)
        for index in range(16)
    ]


def test_atr_does_not_use_bars_after_signal_bar() -> None:
    bars = _bars()
    signal = bars[14].at
    baseline = compute_atr(bars, signal, period=14)
    changed_future = list(bars)
    changed_future[15] = Bar(changed_future[15].at, 10_000, 20_000, 1, 10_000)
    assert compute_atr(changed_future, signal, period=14) == baseline


def test_atr_requires_a_previous_close() -> None:
    bars = _bars()[:14]
    assert compute_atr(bars, bars[-1].at, period=14) is None


def _retention_row(deal: str, account: str) -> dict[str, object]:
    context = {
        "captured_at": "2026-01-01T00:00:00+00:00",
        "source": "alert_payload",
        "timeframe": "3m",
        "alert_id": "alert-shared",
        "volume": {"value": None, "missing_reason": "volume_not_provided"},
        "spread_slippage": {"value": None, "missing_reason": "spread_not_provided"},
        "session": {"value": None, "missing_reason": "session_not_provided"},
        "news": {"value": None, "missing_reason": "news_not_provided"},
        "indicator_state": {"value": None, "missing_reason": "indicator_not_provided"},
        "exit_cost_model": {"value": None, "missing_reason": "cost_model_not_provided"},
        "missing_fields": [
            "volume",
            "spread_slippage",
            "session",
            "news",
            "indicator_state",
            "exit_cost_model",
        ],
    }
    return {
        "deal_id": deal,
        "cycle_id": "cycle-shared",
        "epic": "US100",
        "direction": "BUY",
        "entry_at": "2026-01-01T00:00:00+00:00",
        "closed_at": "2026-01-01T00:03:00+00:00",
        "entry_price": "100",
        "close_price": "101",
        "size": "1",
        "pnl": "1",
        "close_reason": "take_profit",
        "plan": {"entry": "100", "stop": "99", "tp1": "101"},
        "entry_snapshot": {
            "market_context": context,
            "signal_bar": {"at": "2026-01-01T00:00:00+00:00"},
        },
        "candle_path": [{"at": "2026-01-01T00:03:00+00:00"}],
        "lifecycle": {"result": {"deal_id": deal}},
        "account_id": account,
    }


def test_derived_rows_round_trip_context_and_keep_account_deals_separate(monkeypatch) -> None:
    bars = [
        Bar(datetime(2026, 1, 1, 0, minute, tzinfo=UTC), 100, 101, 99, 100) for minute in range(4)
    ]
    monkeypatch.setattr(
        "t342_offline_trade_path_reconstruction.load_bars",
        lambda *_args, **_kwargs: bars,
    )
    rows = [
        normalise_trade(_retention_row("deal-01", "acct-01"), "Account 01"),
        normalise_trade(_retention_row("deal-02", "acct-02"), "Account 02"),
    ]
    report = reconstruct(rows, Path("unused"))
    derived = report["trades"]
    assert {(row["account"], row["deal_id"], row["account_id"]) for row in derived} == {
        ("Account 01", "deal-01", "acct-01"),
        ("Account 02", "deal-02", "acct-02"),
    }
    assert all(row["cycle_id"] == "cycle-shared" for row in derived)
    assert all(row["alert_id"] == "alert-shared" for row in derived)
    assert derived[0]["market_context"] == derived[1]["market_context"]
    assert derived[0]["entry_snapshot"]["market_context"] == derived[0]["market_context"]
    assert derived[0]["plan"]["stop"] == "99"
    assert derived[0]["candle_path"] == [{"at": "2026-01-01T00:03:00+00:00"}]
    assert derived[0]["lifecycle"]["result"]["deal_id"] == "deal-01"
    assert set(derived[0]["market_context"]["missing_fields"]) == {
        "volume",
        "spread_slippage",
        "session",
        "news",
        "indicator_state",
        "exit_cost_model",
    }
