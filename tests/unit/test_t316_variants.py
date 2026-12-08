import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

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
