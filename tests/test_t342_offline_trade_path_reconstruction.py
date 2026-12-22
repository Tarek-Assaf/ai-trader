import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from t342_offline_trade_path_reconstruction import Bar, compute_atr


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
