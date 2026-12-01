"""What the agent has already read and tried, so each cycle builds on the last."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

MAX_LESSONS = 60
MAX_QUERIES = 200
MAX_URLS = 2000
MAX_TESTED = 5000


class DiscoveryMemory:
    """A small JSON file: tested strategy hashes, queries, urls read and lessons learned."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.data: dict[str, Any] = {
            "tested": {},
            "queries": [],
            "urls": [],
            "lessons": [],
            "cycles": 0,
            "forgotten_trials": 0,
        }
        self._load()

    def _load(self) -> None:
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(loaded, dict):
            for key, default in self.data.items():
                value = loaded.get(key, default)
                if isinstance(value, type(default)):
                    self.data[key] = value

    def save(self) -> None:
        self.data["queries"] = self.data["queries"][-MAX_QUERIES:]
        self.data["urls"] = self.data["urls"][-MAX_URLS:]
        self.data["lessons"] = self.data["lessons"][-MAX_LESSONS:]
        tested = self.data["tested"]
        if len(tested) > MAX_TESTED:
            excess = len(tested) - MAX_TESTED
            for key in list(tested)[:excess]:
                del tested[key]
            self.data["forgotten_trials"] = int(self.data["forgotten_trials"]) + excess
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(self.data, stream, indent=1, sort_keys=True)
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    # -- read --------------------------------------------------------------------------------
    def was_tested(self, spec_hash: str) -> bool:
        return spec_hash in self.data["tested"]

    def url_seen(self, url: str) -> bool:
        return url in self.data["urls"]

    def recent_queries(self, count: int = 20) -> list[str]:
        return list(self.data["queries"][-count:])

    def lessons(self, count: int = 12) -> list[str]:
        # The model reads these, so lessons saved by earlier builds that name the sealed
        # holdout stay in the file and are never handed back.
        visible = [item for item in self.data["lessons"] if "holdout" not in str(item).lower()]
        return list(visible[-count:])

    def near_misses(self, count: int = 5) -> list[dict[str, Any]]:
        """Tested strategies with the best out-of-sample factor, for the next cycle to extend."""
        rows = [
            {"spec_hash": key, **value}
            for key, value in self.data["tested"].items()
            if isinstance(value, dict) and isinstance(value.get("spec"), dict)
        ]
        rows.sort(key=lambda item: float(item.get("oos_pf") or 0.0), reverse=True)
        return rows[:count]

    # -- write -------------------------------------------------------------------------------
    def remember_query(self, query: str) -> None:
        if query not in self.data["queries"]:
            self.data["queries"].append(query)

    def remember_url(self, url: str) -> None:
        if url not in self.data["urls"]:
            self.data["urls"].append(url)

    def remember_lesson(self, lesson: str) -> None:
        text = lesson.strip()[:500]
        if text and text not in self.data["lessons"]:
            self.data["lessons"].append(text)

    def remember_test(
        self,
        spec_hash: str,
        *,
        name: str,
        verdict: str,
        reason: str,
        oos_pf: float | None,
        trades: int | None,
        spec: dict[str, Any],
    ) -> None:
        self.data["tested"][spec_hash] = {
            "name": name,
            "verdict": verdict,
            "reason": reason[:160],
            "oos_pf": oos_pf,
            "trades": trades,
            "spec": spec,
        }

    def finish_cycle(self) -> None:
        self.data["cycles"] = int(self.data["cycles"]) + 1
        self.save()
