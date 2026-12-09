from __future__ import annotations

from types import SimpleNamespace

from trader.runtime.approval import SAFETY_RULES, GuardedEntrySubmitter


class _Approval:
    def __init__(self) -> None:
        self.rules: list[tuple[str, ...]] = []

    def evaluate_sync(
        self, intent, context, cycle_id, *, safety_only=False, safety_rules=SAFETY_RULES
    ):
        assert safety_only
        self.rules.append(tuple(safety_rules))
        return SimpleNamespace(approved=True, reasons=())


def test_relaxed_entries_check_only_market_open_when_the_drawdown_skip_is_on() -> None:
    approval = _Approval()
    on = GuardedEntrySubmitter(approval, object(), bypass_relaxed=True, skip_drawdown_relaxed=True)
    on._safety_check(None, "c1", relaxed=True)
    on._safety_check(None, "c2", relaxed=False)  # not a TradingView entry: nothing is skipped
    off = GuardedEntrySubmitter(approval, object(), bypass_relaxed=True)
    off._safety_check(None, "c3", relaxed=True)
    assert approval.rules == [("market_open",), SAFETY_RULES, SAFETY_RULES]
    assert "drawdown" in SAFETY_RULES
