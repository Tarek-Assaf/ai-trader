"""Keep a model request inside its input budget, and keep the sealed holdout out of it."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping
from typing import Any

_TEXT_CAPS = (1500, 1000, 700, 450, 300, 180)
_CLIPPED_KEYS = frozenset({"summary", "last_result", "lessons", "lessons_so_far"})
_SHRINKABLE = frozenset(
    {
        "untrusted_documents",
        "lessons_so_far",
        "already_searched",
        "lessons",
        "closest_so_far",
        "strategies",
        "results",
    }
)
_OLDEST_FIRST = frozenset({"lessons_so_far", "already_searched", "lessons"})


def fit_payload(
    payload: dict[str, Any], fits: Callable[[dict[str, Any]], bool]
) -> dict[str, Any] | None:
    """Shorten long texts, then drop list items, until ``fits``; None if it never does.

    Only research data is trimmed.  Tasks, rules, grammar and strategy specs stay whole.
    """
    if fits(payload):
        return payload
    data: dict[str, Any] = json.loads(json.dumps(payload))
    for cap in _TEXT_CAPS:
        data = _clip(data, cap, False)
        if fits(data):
            return data
    while True:
        lists = [(key, items) for key, items in _lists(data) if len(items) > 1]
        if not lists:
            return None
        key, items = max(lists, key=lambda pair: len(json.dumps(pair[1])))
        items.pop(0 if key in _OLDEST_FIRST else -1)
        if fits(data):
            return data


def _clip(value: Any, cap: int, active: bool) -> Any:
    if isinstance(value, dict):
        return {key: _clip(item, cap, key in _CLIPPED_KEYS) for key, item in value.items()}
    if isinstance(value, list):
        return [_clip(item, cap, active) for item in value]
    if isinstance(value, str) and active:
        return value[:cap]
    return value


def _lists(value: Any) -> Iterator[tuple[str, list[Any]]]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in _SHRINKABLE and isinstance(item, list):
                yield key, item
            yield from _lists(item)
    elif isinstance(value, list):
        for item in value:
            yield from _lists(item)


# The sealed holdout judges a strategy once.  If the model saw holdout results it would tune
# towards them, so they appear in the owner's report and never in a prompt.
def model_metrics(metrics: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in metrics.items() if "holdout" not in key}


def model_reason(reason: str) -> str:
    return ",".join(part for part in reason.split(",") if "holdout" not in part)
