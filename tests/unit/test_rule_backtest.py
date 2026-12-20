from __future__ import annotations

from datetime import UTC, datetime, timedelta

from trader.discovery import rule_backtest as rb
from trader.discovery.volume_study import Bar


def _bars(closes: list[float], highs: list[float] | None = None) -> list[Bar]:
    start = datetime(2024, 7, 1, 13, 30, tzinfo=UTC)
    bars = []
    for i, close in enumerate(closes):
        high = highs[i] if highs else close + 0.1
        bars.append(Bar(start + timedelta(minutes=3 * i), close, high, close - 0.1, close, 100.0))
    return bars


def test_short_time_exit_pays_when_price_falls() -> None:
    bars = _bars([100.0 - i * 0.1 for i in range(40)])
    price, reason, held = rb.run_trade(bars, 1, -1, 1.0, "time", 0.0, set())
    assert reason == "time" and held == rb.HORIZON_BARS
    assert price < bars[1].open


def test_short_stop_hits_before_the_time_exit() -> None:
    highs = [100.1] * 40
    highs[5] = 103.0
    bars = _bars([100.0] * 40, highs)
    price, reason, held = rb.run_trade(bars, 1, -1, 1.0, "stop_1atr", 1.0, set())
    assert reason == "stop" and held == 5 and price == 101.0  # entry 100 + 1 ATR


def test_stop_gap_exits_at_the_open_not_at_the_stop() -> None:
    bars = _bars([100.0] * 10)
    bars[3] = Bar(bars[3].start, 105.0, 106.0, 104.0, 105.0, 100.0)  # gaps through the 101 stop
    price, reason, _held = rb.run_trade(bars, 1, -1, 1.0, "stop_1atr", 1.0, set())
    assert reason == "stop" and price == 105.0


def test_flip_exit_uses_the_reverse_cross_bar_close() -> None:
    bars = _bars([100.0, 100.0, 99.0, 98.0, 99.5, 99.5])
    price, reason, held = rb.run_trade(bars, 1, -1, 1.0, "flip", 0.0, {4})
    assert reason == "flip" and price == 99.5 and held == 4


def test_stats_and_loser_study_separate_winners_and_losers() -> None:
    def trade(pnl: float, relvol: float, held: int = 10) -> rb.Trade:
        return rb.Trade(
            "time",
            -1,
            "2024-07-01T13:30:00+00:00",
            100,
            99,
            "time",
            held,
            pnl,
            pnl,
            1.0,
            relvol,
            -0.2,
            -0.1,
            10,
            2024,
        )

    trades = [trade(1.0, 3.0), trade(2.0, 3.5), trade(-1.0, 1.6, 3), trade(-1.0, 1.7, 8)]
    result = rb.stats(trades)
    assert result["trades"] == 4 and result["win_rate"] == 0.5 and result["profit_factor"] == 1.5
    study = rb.loser_study(trades)
    assert (
        study["signal_bar_means"]["relvol"]["winners"]
        > study["signal_bar_means"]["relvol"]["losers"]
    )
    assert study["losers_stopped_within_6_bars"] == 1
