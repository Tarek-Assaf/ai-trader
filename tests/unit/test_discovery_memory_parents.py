from __future__ import annotations

from pathlib import Path

from trader.discovery.memory import DiscoveryMemory, idea_of, lineage_depth


def _remember(
    memory: DiscoveryMemory, key: str, name: str, pf: float, instrument: str = "XAUUSD"
) -> None:
    memory.remember_test(
        key,
        name=name,
        verdict="rejected",
        reason="x",
        oos_pf=pf,
        trades=100,
        spec={"instrument": instrument, "timeframe_minutes": 5},
    )


def test_lineage_depth_counts_edit_prefixes() -> None:
    assert lineage_depth("modified modified refined modified XAU reclaim") == 4
    assert lineage_depth("XAU reclaim") == 0
    assert idea_of("modified refined XAU reclaim") == "xau reclaim"


def test_near_misses_skip_deep_copies_and_repeat_ideas(tmp_path: Path) -> None:
    memory = DiscoveryMemory(tmp_path / "m.json")
    _remember(memory, "deep", "modified modified modified modified XAU reclaim", 1.6)
    _remember(memory, "first", "XAU reclaim", 1.5)
    _remember(memory, "twin", "modified XAU reclaim", 1.4)
    _remember(memory, "other", "NSX opening range", 1.1, "NSXUSD")
    picked = [row["spec_hash"] for row in memory.near_misses(5)]
    assert picked == ["first", "other"]
