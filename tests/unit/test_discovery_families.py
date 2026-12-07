from __future__ import annotations

from trader.discovery.families import coverage, family_of, underexplored


def _spec(*indicators: str) -> dict:
    return {"entry_conditions": [{"indicator": name} for name in indicators]}


def test_a_strategy_is_classified_by_its_indicators() -> None:
    assert family_of(_spec("ema", "prior_day_low")) == "prior day levels"
    assert family_of(_spec("rsi")) == "oscillator"
    assert family_of(_spec("ema")) == "moving average"
    assert family_of(_spec("utc_minute")) == "time of day"
    assert family_of({"entry_conditions": []}) == "other"


def test_coverage_counts_and_the_least_tried_families_come_first() -> None:
    tested = {
        "a": {"spec": _spec("rsi"), "oos_pf": 1.2, "trades": 80},
        "b": {"spec": _spec("rsi"), "oos_pf": 1.4, "trades": 120},
        "c": {"spec": _spec("ema"), "oos_pf": 0.9, "trades": 50},
    }
    rows = {row["family"]: row for row in coverage(tested)}
    assert rows["oscillator"]["tested"] == 2 and rows["oscillator"]["best_oos_pf"] == 1.4
    assert rows["oscillator"]["most_trades"] == 120
    assert "oscillator" not in underexplored(tested, 3)
    assert "other" not in underexplored(tested, 20)
