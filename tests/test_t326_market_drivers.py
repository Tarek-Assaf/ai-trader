import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.research.t326_market_drivers import planted_effect_test, study

from trader.data.resample import Candle


def _candles(count: int = 180) -> tuple[Candle, ...]:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    return tuple(
        Candle(
            start + timedelta(minutes=5 * i),
            100 + i * 0.01,
            100.2 + i * 0.01,
            99.8 + i * 0.01,
            100 + i * 0.01 + (0.05 if i % 9 == 0 else 0),
        )
        for i in range(count)
    )


def test_planted_effect_is_detected() -> None:
    assert planted_effect_test()["passed"]


def test_study_marks_causal_and_keeps_report_shape() -> None:
    result = study(_candles(), "NSXUSD", 4.0, 5)
    assert result["no_lookahead"] is True
    assert result["walk_forward"]["no_lookahead"] is True
    assert result["planted_effect_test"]["passed"] is True
