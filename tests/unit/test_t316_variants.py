import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location(
    "t316_revised_variants",
    Path(__file__).parents[2] / "scripts" / "lab_t316_variants.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_variant_dimensions_are_bounded_and_complete():
    specs = MODULE.make_specs(frozenset({9, 10}))
    assert len(specs) == 24
    assert {spec.name for spec in specs} == {"one_target", "two_target", "three_target"}
    assert {spec.breakeven for spec in specs} == {False, True}
    assert {spec.trailing_atr for spec in specs} == {None, 1.0}
    assert {spec.window for spec in specs} == {"all", "seed_hours"}
    assert all(sum(spec.weights) == 1.0 for spec in specs)


def test_session_filter_uses_utc_and_seed_hours():
    seed = frozenset({9, 10})
    assert MODULE.session_ok(datetime(2026, 1, 1, 9, tzinfo=UTC), "seed_hours", seed)
    assert not MODULE.session_ok(datetime(2026, 1, 1, 11, tzinfo=UTC), "seed_hours", seed)
    assert MODULE.session_ok(datetime(2026, 1, 1, 14, tzinfo=UTC), "new_york", seed)


def _bar(low: float, high: float, close: float, minute: int) -> SimpleNamespace:
    return SimpleNamespace(
        low=low,
        high=high,
        close=close,
        ts_utc=datetime(2026, 1, 1, 0, minute, tzinfo=UTC),
    )


def _run_variant(monkeypatch, bars, atr, spec):
    features = SimpleNamespace(
        bars=tuple(bars),
        atr=tuple(atr),
        signals=("long",) + (None,) * (len(bars) - 1),
    )
    params = SimpleNamespace(refresh_bars=10)
    monkeypatch.setattr(MODULE, "_passes", lambda *args: True)
    monkeypatch.setattr(MODULE, "_risk", lambda *args: (90.0, 10.0))
    return MODULE.simulate_variant(features, params, spec, frozenset())


def test_stop_hit_books_actual_trailing_stop_for_remaining_size(monkeypatch):
    spec = MODULE.ExitSpec("two_target", (1.0, 3.0), (0.4, 0.6), False, 0.5, "all")
    trades = _run_variant(
        monkeypatch,
        [_bar(100, 100, 100, 0), _bar(100, 110, 118, 1), _bar(117, 118, 117, 2)],
        [None, 2.0, None],
        spec,
    )
    assert trades[0].real_r == pytest.approx(1.42)


def test_reached_level_never_decreases_on_lower_retouch(monkeypatch):
    spec = MODULE.ExitSpec("three_target", (1.0, 2.0, 3.0), (0.4, 0.3, 0.3), False, None, "all")
    trades = _run_variant(
        monkeypatch,
        [
            _bar(100, 100, 100, 0),
            _bar(100, 121, 121, 1),
            _bar(100, 110, 110, 2),
            _bar(90, 95, 90, 3),
        ],
        [None, None, None, None],
        spec,
    )
    assert trades[0].real_r == pytest.approx(0.7)
