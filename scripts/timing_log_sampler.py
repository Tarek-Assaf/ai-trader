"""Read-only sampler for alert_to_entry_ms rows in rotated trader logs."""

from __future__ import annotations

import argparse
import glob
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TIMING_RE = re.compile(r"\balert_to_entry_ms=(?P<value>\d+(?:\.\d+)?)\b")
CYCLE_RE = re.compile(r"\bcycle_id=(?P<cycle>[^\s,]+)")
UTC_RE = re.compile(
    r"(?P<timestamp>"
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})"
    r"|\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d{3})?"
    r")"
)


@dataclass(frozen=True)
class Sample:
    account: str
    cycle_id: str | None
    value_ms: float
    timestamp: str | None
    path: str
    line: int


def nearest_rank(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    rank = max(1, math.ceil(quantile * len(values)))
    return sorted(values)[rank - 1]


def expand_paths(patterns: list[str]) -> list[Path]:
    paths: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern))
        for candidate in matches or [pattern]:
            path = Path(candidate)
            if path.is_file() and path not in paths:
                paths.append(path)
    return paths


def account_for(path: Path) -> str:
    return "account_02" if "trader_02" in path.name else "account_01"


def read_samples(paths: list[Path]) -> tuple[list[Sample], list[dict[str, Any]]]:
    samples: list[Sample] = []
    errors: list[dict[str, Any]] = []
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            errors.append({"path": str(path), "error": str(exc)})
            continue
        for line_number, line in enumerate(lines, 1):
            match = TIMING_RE.search(line)
            if match is None:
                continue
            value = float(match.group("value"))
            if not math.isfinite(value) or value < 0:
                errors.append({"path": str(path), "line": line_number, "error": "invalid timing"})
                continue
            timestamp_match = UTC_RE.search(line)
            cycle_match = CYCLE_RE.search(line)
            samples.append(
                Sample(
                    account=account_for(path),
                    cycle_id=cycle_match.group("cycle") if cycle_match else None,
                    value_ms=value,
                    timestamp=timestamp_match.group("timestamp") if timestamp_match else None,
                    path=str(path),
                    line=line_number,
                )
            )
    return samples, errors


def _deduplicate(samples: list[Sample]) -> tuple[list[Sample], list[dict[str, Any]]]:
    kept: list[Sample] = []
    seen: set[tuple[str, str]] = set()
    duplicates: list[dict[str, Any]] = []
    for sample in samples:
        if sample.cycle_id is None:
            kept.append(sample)
            continue
        key = (sample.account, sample.cycle_id)
        if key in seen:
            duplicates.append(
                {
                    "account": sample.account,
                    "cycle_id": sample.cycle_id,
                    "path": sample.path,
                    "line": sample.line,
                }
            )
            continue
        seen.add(key)
        kept.append(sample)
    return kept, duplicates


def _stats(samples: list[Sample]) -> dict[str, Any]:
    values = [sample.value_ms for sample in samples]
    return {
        "sample_count": len(values),
        "median_ms": nearest_rank(values, 0.5),
        "p95_ms": nearest_rank(values, 0.95),
        "min_ms": min(values) if values else None,
        "max_ms": max(values) if values else None,
    }


def report(patterns: list[str]) -> dict[str, Any]:
    paths = expand_paths(patterns)
    samples, errors = read_samples(paths)
    samples, duplicates = _deduplicate(samples)
    timestamps = sorted(sample.timestamp for sample in samples if sample.timestamp is not None)
    files: list[dict[str, Any]] = []
    for path in paths:
        file_samples = [sample for sample in samples if sample.path == str(path)]
        file_timestamps = sorted(
            sample.timestamp for sample in file_samples if sample.timestamp is not None
        )
        files.append(
            {
                "path": str(path),
                "sample_count": len(file_samples),
                "utc_start": file_timestamps[0] if file_timestamps else None,
                "utc_end": file_timestamps[-1] if file_timestamps else None,
            }
        )
    accounts = {
        account: _stats([sample for sample in samples if sample.account == account])
        for account in sorted({sample.account for sample in samples})
    }
    return {
        "patterns": patterns,
        "files": files,
        "utc_range": {
            "start": timestamps[0] if timestamps else None,
            "end": timestamps[-1] if timestamps else None,
        },
        "duplicates": duplicates,
        "errors": errors,
        "overall": _stats(samples),
        "accounts": accounts,
    }


def markdown(result: dict[str, Any]) -> str:
    overall = result["overall"]
    lines = [
        "# Trader alert-to-entry timing",
        "",
        f"- Files read: {', '.join(item['path'] for item in result['files']) or 'none'}",
        (
            f"- UTC range: {result['utc_range']['start'] or 'unavailable'} to "
            f"{result['utc_range']['end'] or 'unavailable'}"
        ),
        f"- Samples: {overall['sample_count']}",
        f"- Median: {overall['median_ms']} ms",
        f"- p95 (nearest-rank): {overall['p95_ms']} ms",
        "",
        "## Per account",
        "",
        "| account | samples | median ms | p95 ms |",
        "|---|---:|---:|---:|",
    ]
    for account, stats in result["accounts"].items():
        lines.append(
            f"| {account} | {stats['sample_count']} | {stats['median_ms']} | {stats['p95_ms']} |"
        )
    if result["duplicates"]:
        lines.extend(["", f"Duplicates ignored (first record wins): {len(result['duplicates'])}"])
    if result["errors"]:
        lines.extend(["", f"Read errors: {len(result['errors'])}"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read alert_to_entry_ms from rotated trader logs")
    parser.add_argument(
        "patterns",
        nargs="*",
        default=["/workspace/logs/trader*.log*"],
        help="log files or glob patterns (default: /workspace/logs/trader*.log*)",
    )
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--markdown-out", type=Path)
    args = parser.parse_args(argv)
    result = report(args.patterns)
    output = markdown(result)
    print(output, end="")
    if args.json_out:
        args.json_out.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if args.markdown_out:
        args.markdown_out.write_text(output, encoding="utf-8")
    return 0 if result["overall"]["sample_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
