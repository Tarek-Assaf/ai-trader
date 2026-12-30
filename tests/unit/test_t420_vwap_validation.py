from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "scripts" / "research"))

from t417_vwap_validation import random_control  # noqa: E402

from trader.discovery.volume_study import Bar  # noqa: E402


def test_random_control_uses_same_r_denominator_as_signal_path() -> None:
    start = datetime(2020, 1, 2, 14, 30, tzinfo=UTC)
    bars = [
        Bar(start + timedelta(minutes=15 * i), 100.0, 101.0, 99.0, 100.0, 1.0) for i in range(30)
    ]

    result = random_control(
        bars,
        count=2,
        flips=set(),
        variant="time_6",
        cost=2.0,
        years={2020},
    )

    # ATR is 2, stop risk is 1.5 ATR, and the flat path loses exactly the cost.
    assert result["mean_of_rep_means_r"] == -round(2.0 / 3.0, 6)
    assert result["per_year"]["2020"]["mean_of_rep_means_r"] == -round(2.0 / 3.0, 6)
