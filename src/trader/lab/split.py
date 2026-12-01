"""Where the Strategy Lab cuts non-holdout history; the discovery agent uses the same cut."""

from __future__ import annotations

TRAIN_SHARE = 0.8


def train_bar_count(total: int) -> int:
    """Bars in the in-sample slice; the bars after it are Gate 1's out-of-sample slice."""
    return max(1, int(total * TRAIN_SHARE))
