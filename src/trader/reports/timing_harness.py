"""Offline, fixture-only timing analysis for the T-320 execution contract.

This module deliberately contains no broker, webhook, Telegram, or runtime
imports.  It reads sanitized JSONL records and produces deterministic timing
metrics for review.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from argparse import ArgumentParser
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

STAGE_ORDER: tuple[str, ...] = (
    "webhook_receipt",
    "parse",
    "signal_handling",
    "sizing",
    "guardian_approval",
    "reservation",
    "protective_leg_submit",
    "broker_receipt_validation",
    "journal_write",
    "post_submit_verification",
    "telegram_send",
)
RECEIPT_STAGE = "webhook_receipt"
ENTRY_STAGE = "broker_receipt_validation"
SECRET_KEY = re.compile(
    r"(?:secret|token|password|api[_-]?key|authorization|security[_-]?token|cst)",
    re.IGNORECASE,
)


class TimingFixtureError(ValueError):
    """Raised when a fixture record cannot be safely interpreted."""


def nearest_rank(values: list[float], quantile: float) -> float | None:
    """Return a deterministic nearest-rank percentile, or ``None`` for empty input."""

    if not values:
        return None
    if not 0.0 <= quantile <= 1.0:
        raise ValueError("quantile must be between 0 and 1")
    ordered = sorted(values)
    rank = max(1, math.ceil(quantile * len(ordered)))
    return ordered[rank - 1]


def _reject_secret_keys(value: Any, path: str = "record") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            key_text = str(key)
            if SECRET_KEY.search(key_text):
                raise TimingFixtureError(f"secret-looking fixture field: {path}.{key_text}")
            _reject_secret_keys(child, f"{path}.{key_text}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_secret_keys(child, f"{path}[{index}]")


@dataclass(frozen=True)
class TimingRecord:
    """One sanitized cycle/account timing record."""

    cycle_id: str
    account_id: str
    receipt_utc: str
    stages: Mapping[str, int]
    reduction_events: tuple[Mapping[str, Any], ...]

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> TimingRecord:
        _reject_secret_keys(raw)
        cycle_id = raw.get("cycle_id")
        account_id = raw.get("account_id")
        receipt_utc = raw.get("receipt_utc")
        stages_raw = raw.get("stages")
        reductions_raw = raw.get("reduction_events", [])
        if not (
            isinstance(cycle_id, str)
            and cycle_id
            and isinstance(account_id, str)
            and account_id
            and isinstance(receipt_utc, str)
            and receipt_utc
        ):
            raise TimingFixtureError(
                "cycle_id, account_id and receipt_utc must be non-empty strings"
            )
        if not isinstance(stages_raw, Mapping):
            raise TimingFixtureError("stages must be an object")
        if not isinstance(reductions_raw, list) or not all(
            isinstance(item, Mapping) for item in reductions_raw
        ):
            raise TimingFixtureError("reduction_events must be a list of objects")

        stages: dict[str, int] = {}
        for name, stage in stages_raw.items():
            if not isinstance(name, str) or not isinstance(stage, Mapping):
                raise TimingFixtureError("each stage must be an object")
            timestamp = stage.get("monotonic_ns")
            if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
                raise TimingFixtureError(
                    f"stage {name} monotonic_ns must be a non-negative integer"
                )
            stages[name] = timestamp

        previous: int | None = None
        for name in STAGE_ORDER:
            if name not in stages:
                continue
            current = stages[name]
            if previous is not None and current < previous:
                raise TimingFixtureError(f"stage clock moved backwards at {name}")
            previous = current

        for event in reductions_raw:
            timestamp = event.get("monotonic_ns")
            if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
                raise TimingFixtureError("each reduction event needs monotonic_ns")

        return cls(
            cycle_id=cycle_id,
            account_id=account_id,
            receipt_utc=receipt_utc,
            stages=stages,
            reduction_events=tuple(reductions_raw),
        )

    @property
    def key(self) -> tuple[str, str]:
        return self.cycle_id, self.account_id

    def metrics(self) -> dict[str, Any]:
        receipt = self.stages.get(RECEIPT_STAGE)
        entry = self.stages.get(ENTRY_STAGE)
        missing = [name for name in (RECEIPT_STAGE, ENTRY_STAGE) if name not in self.stages]
        protective = self.stages.get("protective_leg_submit")
        violation = False
        if self.reduction_events:
            if protective is None or entry is None:
                violation = True
            else:
                violation = any(event["monotonic_ns"] < entry for event in self.reduction_events)

        adjacent: dict[str, float] = {}
        present = [(name, self.stages[name]) for name in STAGE_ORDER if name in self.stages]
        for (left_name, left), (right_name, right) in zip(present, present[1:], strict=False):
            adjacent[f"{left_name}_to_{right_name}_ms"] = (right - left) / 1_000_000
        return {
            "cycle_id": self.cycle_id,
            "account_id": self.account_id,
            "receipt_utc": self.receipt_utc,
            "missing_stages": missing,
            "protective_leg_order_violation": violation,
            "adjacent_ms": adjacent,
            "receipt_to_entry_ms": None
            if receipt is None or entry is None
            else (entry - receipt) / 1_000_000,
            "receipt_to_protective_submit_ms": (
                None
                if receipt is None or protective is None
                else (protective - receipt) / 1_000_000
            ),
            "receipt_to_journal_ms": self._elapsed(receipt, "journal_write"),
            "receipt_to_post_submit_ms": self._elapsed(receipt, "post_submit_verification"),
            "receipt_to_telegram_ms": self._elapsed(receipt, "telegram_send"),
            "status": "invalid_order" if violation else ("incomplete" if missing else "complete"),
        }

    def _elapsed(self, receipt: int | None, stage: str) -> float | None:
        timestamp = self.stages.get(stage)
        return None if receipt is None or timestamp is None else (timestamp - receipt) / 1_000_000


@dataclass
class TimingHarness:
    records: list[TimingRecord]
    duplicates: list[dict[str, Any]]
    errors: list[dict[str, Any]]
    fixture_path: str | None = None
    minimum_sample: int = 2
    median_target_ms: float = 1_500.0
    p95_target_ms: float = 2_500.0

    @classmethod
    def from_jsonl(cls, path: Path, **kwargs: Any) -> TimingHarness:
        return cls.from_jsonl_paths([path], **kwargs)

    @classmethod
    def from_jsonl_paths(cls, paths: list[Path], **kwargs: Any) -> TimingHarness:
        records: list[TimingRecord] = []
        duplicates: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for path in paths:
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    raw = json.loads(line)
                    if not isinstance(raw, Mapping):
                        raise TimingFixtureError("record must be an object")
                    record = TimingRecord.from_mapping(raw)
                    if record.key in seen:
                        duplicates.append(
                            {
                                "file": str(path),
                                "line": line_number,
                                "cycle_id": record.cycle_id,
                                "account_id": record.account_id,
                            }
                        )
                        continue
                    seen.add(record.key)
                    records.append(record)
                except (json.JSONDecodeError, TimingFixtureError, TypeError, ValueError) as exc:
                    errors.append({"file": str(path), "line": line_number, "error": str(exc)})
        return cls(records, duplicates, errors, fixture_path=",".join(map(str, paths)), **kwargs)

    def _stats(self, metrics: list[dict[str, Any]]) -> dict[str, Any]:
        values = [
            float(item["receipt_to_entry_ms"])
            for item in metrics
            if item["receipt_to_entry_ms"] is not None
        ]
        median = nearest_rank(values, 0.5)
        p95 = nearest_rank(values, 0.95)
        return {
            "sample_count": len(values),
            "median_receipt_to_entry_ms": median,
            "p95_receipt_to_entry_ms": p95,
            "min_receipt_to_entry_ms": min(values) if values else None,
            "max_receipt_to_entry_ms": max(values) if values else None,
            "thresholds": {"median_ms": self.median_target_ms, "p95_ms": self.p95_target_ms},
        }

    def report(self) -> dict[str, Any]:
        metrics = [record.metrics() for record in self.records]
        invalid = [item for item in metrics if item["status"] != "complete"]
        valid = [item for item in metrics if item["status"] == "complete"]
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in valid:
            grouped[item["account_id"]].append(item)
        account_stats = {account: self._stats(items) for account, items in sorted(grouped.items())}
        overall = self._stats(valid)
        insufficient = bool(
            self.duplicates or self.errors or invalid or len(valid) < self.minimum_sample
        )
        passed = (
            not insufficient
            and overall["median_receipt_to_entry_ms"] is not None
            and overall["p95_receipt_to_entry_ms"] is not None
            and overall["median_receipt_to_entry_ms"] <= self.median_target_ms
            and overall["p95_receipt_to_entry_ms"] <= self.p95_target_ms
        )
        return {
            "fixture_path": self.fixture_path,
            "utc_range": self._utc_range(),
            "verdict": "insufficient_evidence" if insufficient else ("pass" if passed else "fail"),
            "minimum_sample": self.minimum_sample,
            "duplicates": self.duplicates,
            "errors": self.errors,
            "invalid_record_count": len(invalid),
            "records": metrics,
            "overall": overall,
            "accounts": account_stats,
        }

    def _utc_range(self) -> dict[str, str | None]:
        values = sorted(record.receipt_utc for record in self.records)
        return {"start": values[0] if values else None, "end": values[-1] if values else None}

    def markdown(self) -> str:
        report = self.report()
        overall = report["overall"]
        lines = [
            "# Recorded timing harness",
            "",
            f"- Fixture: `{report['fixture_path'] or 'inline'}`",
            f"- UTC range: `{report['utc_range']['start']}` to `{report['utc_range']['end']}`",
            f"- Verdict: **{report['verdict']}**",
            (
                f"- Records: {len(report['records'])}; valid sample: "
                f"{overall['sample_count']}; minimum: {report['minimum_sample']}"
            ),
            "",
            "## Overall",
            "",
            "| metric | value |",
            "|---|---:|",
            f"| median receipt-to-entry | {overall['median_receipt_to_entry_ms']} ms |",
            f"| p95 receipt-to-entry | {overall['p95_receipt_to_entry_ms']} ms |",
            (
                f"| min / max | {overall['min_receipt_to_entry_ms']} / "
                f"{overall['max_receipt_to_entry_ms']} ms |"
            ),
            "",
            "## Per account",
            "",
            "| account | n | median ms | p95 ms |",
            "|---|---:|---:|---:|",
        ]
        for account, stats in report["accounts"].items():
            lines.append(
                f"| {account} | {stats['sample_count']} | "
                f"{stats['median_receipt_to_entry_ms']} | {stats['p95_receipt_to_entry_ms']} |"
            )
        if report["duplicates"]:
            lines.extend(["", "Duplicates (first record wins):", ""])
            lines.extend(f"- `{item}`" for item in report["duplicates"])
        if report["errors"]:
            lines.extend(["", "Fixture errors:", ""])
            lines.extend(f"- `{item}`" for item in report["errors"])
        return "\n".join(lines) + "\n"


def _input_paths(arguments: list[str]) -> list[Path]:
    """Resolve an existing current log and its adjacent ``.1`` rotation."""

    paths: list[Path] = []
    for argument in arguments:
        path = Path(argument)
        candidates = [path.with_name(f"{path.name}.1"), path] if path.exists() else [path]
        for candidate in candidates:
            if candidate.exists() and candidate not in paths:
                paths.append(candidate)
    return paths


def _configured_timing_paths() -> list[Path]:
    """Return sanitized timing JSONL paths for the owner-facing report.

    The runtime records are mounted on the ESXi guest.  The path list is
    injectable for deployments and fixtures, while the defaults are deliberately
    bounded to the two timing evidence locations.  ``_input_paths`` adds the
    adjacent ``.1`` rotation for every existing current file.
    """

    configured = os.getenv("TRADER_TIMING_JSONL_PATHS", "").strip()
    if configured:
        candidates = [Path(item) for item in configured.split(os.pathsep) if item.strip()]
    else:
        candidates = [
            Path("/workspace/state/evidence/timing.jsonl"),
            Path("/workspace/state/evidence/timing_02.jsonl"),
        ]
    return _input_paths([str(path) for path in candidates])


def daily_timing_section(
    paths: list[Path] | None = None, *, minimum_sample: int = 2
) -> tuple[str, ...]:
    """Render the read-only timing block used by the daily report.

    Missing natural-alert evidence is explicit ``insufficient_evidence``; it is
    never converted into a pass and no alert, broker call or order is created.
    """

    selected = (
        _input_paths([str(path) for path in paths])
        if paths is not None
        else _configured_timing_paths()
    )
    if selected:
        harness = TimingHarness.from_jsonl_paths(selected, minimum_sample=minimum_sample)
    else:
        harness = TimingHarness(
            records=[],
            duplicates=[],
            errors=[{"error": "no timing JSONL files found"}],
            fixture_path=None,
            minimum_sample=minimum_sample,
        )
    report = harness.report()
    files = ", ".join(f"`{path}`" for path in selected) or "none"
    utc_range = report["utc_range"]
    lines = [
        f"Verdict: {report['verdict']}",
        f"Files read: {files}",
        f"UTC range: {utc_range['start'] or 'unavailable'} to {utc_range['end'] or 'unavailable'}",
    ]
    accounts = report["accounts"]
    if accounts:
        for account, stats in accounts.items():
            lines.append(
                f"{account}: n={stats['sample_count']}, "
                f"median={stats['median_receipt_to_entry_ms']} ms, "
                f"p95={stats['p95_receipt_to_entry_ms']} ms"
            )
    else:
        lines.append("Per-account: insufficient evidence")
    overall = report["overall"]
    lines.append(
        f"Overall: n={overall['sample_count']}, median={overall['median_receipt_to_entry_ms']} ms, "
        f"p95={overall['p95_receipt_to_entry_ms']} ms"
    )
    return tuple(lines)


def main(argv: list[str] | None = None) -> int:
    """Print a report and return zero only when its verdict is ``pass``."""

    parser = ArgumentParser(description="Analyze recorded T-320 timing JSONL fixtures")
    parser.add_argument(
        "paths", nargs="+", help="current JSONL stage log(s); an existing .1 is included"
    )
    parser.add_argument("--minimum-sample", type=int, default=2)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--markdown-out", type=Path)
    args = parser.parse_args(argv)
    paths = _input_paths(args.paths)
    if not paths:
        parser.error(f"fixture file not found: {', '.join(args.paths)}")
    harness = TimingHarness.from_jsonl_paths(paths, minimum_sample=args.minimum_sample)
    report = harness.report()
    markdown = harness.markdown()
    print(markdown, end="")
    if args.json_out:
        args.json_out.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if args.markdown_out:
        args.markdown_out.write_text(markdown, encoding="utf-8")
    return 0 if report["verdict"] == "pass" else 1


if __name__ == "__main__":  # pragma: no cover - exercised by the CLI entry point
    sys.exit(main())
