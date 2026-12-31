from datetime import UTC, datetime, timedelta

import pytest

from trader.agent_org.interfaces import StandingInstruction
from trader.agent_org.standing_instructions import StandingInstructionCache
from trader.agent_org.trade_manager_shadow import TradeManagerShadow, TradeSignal


NOW = datetime(2026, 12, 31, 9, tzinfo=UTC)


def signal() -> TradeSignal:
    return TradeSignal(
        account="acct-02",
        instrument="US100",
        session="ny_open",
        side="buy",
        size=1.0,
        entry=100.0,
        stop=95.0,
    )


def instruction(mode: str = "allow") -> StandingInstruction:
    return StandingInstruction(
        account="acct-02",
        instrument="US100",
        session="ny_open",
        valid_from=NOW - timedelta(minutes=1),
        valid_until=NOW + timedelta(minutes=5),
        mode=mode,
        size_factor=0.5,
        stop_policy="tighten_to_atr:1",
        tp_policy="as_signal",
        manage_plan="default",
        reason="shadow test",
        set_by="trade_manager",
    )


def test_missing_or_expired_si_falls_back_without_mutation() -> None:
    manager = TradeManagerShadow(StandingInstructionCache())
    result = manager.decide(signal(), now=NOW)
    assert result.mode == "allow"
    assert result.size_factor == 1.0
    assert result.si is None


@pytest.mark.parametrize("mode", ["allow", "block", "ask"])
def test_active_si_is_returned_for_shadow_review(mode: str) -> None:
    manager = TradeManagerShadow(StandingInstructionCache([instruction(mode)]))
    result = manager.decide(signal(), now=NOW)
    assert result.mode == mode
    assert result.size_factor == 0.5
    assert result.si is not None


def test_expired_si_falls_back() -> None:
    expired = instruction().model_copy(update={"valid_until": NOW})
    manager = TradeManagerShadow(StandingInstructionCache([expired]))
    assert manager.decide(signal(), now=NOW).si is None


def test_signal_validates_side_and_positive_values() -> None:
    with pytest.raises(ValueError):
        TradeSignal(
            account="acct-02",
            instrument="US100",
            session="ny_open",
            side="hold",
            size=1,
            entry=100,
            stop=95,
        )
