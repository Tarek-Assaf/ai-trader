"""Offline pairing of T-320 timing rows from sanitized trader logs.

The helper intentionally reads text fixtures only.  It never calls a broker,
webhook, runtime service, or Telegram.  Rows that cannot be paired by explicit
``cycle_id`` and ``client_order_id`` are reported rather than guessed.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

OPERATION_CLASSES = frozenset(
    {"entry", "retry", "snapshot_recovery", "protective_stop", "partial_exit"}
)
TIMING_MARKERS = (
    "order submit timing",
    "capital batch leg dispatch timing",
    "capital order leg span",
    "capital order leg timing",
    "capital request timing",
    "staged batch order submit timing",
    "batch order submit timing",
)
FIELD_RE = re.compile(r"\b(?P<key>[A-Za-z_][A-Za-z0-9_]*)=(?P<value>[^\s]+)")
TIMESTAMP_RE = re.compile(
    r"(?P<timestamp>\d{4}-\d{2}-\d{2}(?:T| )\d{2}:\d{2}:\d{2}(?:[,.]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
)


@dataclass(frozen=True)
class TimingRow:
    account: str
    path: str
    line: int
    timestamp: str | None
    kind: str
    cycle_id: str | None
    client_order_id: str | None
    operation_class: str | None
    receipt_to_entry_ms: float | None

    @property
    def pair_key(self) -> str | None:
        if not self.cycle_id or not self.client_order_id:
            return None
        if self.cycle_id.startswith("system:") or self.client_order_id == "null":
            return None
        return f"{self.cycle_id}|{self.client_order_id}"


def expand_paths(patterns: list[str]) -> list[Path]:
    paths: list[Path] = []
    for pattern in patterns:
        matches = sorted(glob.glob(pattern))
        for value in matches or [pattern]:
            path = Path(value)
            if path.is_file() and path not in paths:
                paths.append(path)
    return paths


def account_for(path: Path) -> str:
    return "account_02" if "trader_02" in path.name else "account_01"


def _fields(line: str) -> dict[str, str]:
    return {
        match.group("key"): match.group("value").strip('"\'')
        for match in FIELD_RE.finditer(line)
    }


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) and number >= 0 else None


def read_rows(paths: list[Path]) -> tuple[list[TimingRow], list[dict[str, Any]]]:
    rows: list[TimingRow] = []
    errors: list[dict[str, Any]] = []
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            errors.append({"path": str(path), "error": str(exc)})
            continue
        for line_number, line in enumerate(lines, 1):
            kind = next((marker for marker in TIMING_MARKERS if marker in line), None)
            if kind is None:
                continue
            fields = _fields(line)
            operation = fields.get("operation_class")
            receipt_to_entry = _number(fields.get("alert_to_entry_ms"))
            if fields.get("alert_to_entry_ms") is not None and receipt_to_entry is None:
                errors.append(
                    {"path": str(path), "line": line_number, "error": "invalid alert_to_entry_ms"}
                )
            if operation is not None and operation not in OPERATION_CLASSES:
                errors.append(
                    {
                        "path": str(path),
                        "line": line_number,
                        "error": f"unknown operation_class: {operation}",
                    }
                )
            timestamp_match = TIMESTAMP_RE.search(line)
            rows.append(
                TimingRow(
                    account=account_for(path),
                    path=str(path),
                    line=line_number,
                    timestamp=timestamp_match.group("timestamp") if timestamp_match else None,
                    kind=kind,
                    cycle_id=fields.get("cycle_id"),
                    client_order_id=fields.get("client_order_id"),
                    operation_class=operation,
                    receipt_to_entry_ms=receipt_to_entry,
                )
            )
    return rows, errors


def _row_dict(row: TimingRow) -> dict[str, Any]:
    return {
        "account": row.account,
        "path": row.path,
        "line": row.line,
        "timestamp": row.timestamp,
        "kind": row.kind,
        "cycle_id": row.cycle_id,
        "client_order_id": row.client_order_id,
        "operation_class": row.operation_class,
        "receipt_to_entry_ms": row.receipt_to_entry_ms,
    }


def report(patterns: list[str]) -> dict[str, Any]:
    paths = expand_paths(patterns)
    rows, errors = read_rows(paths)
    cycles: dict[str, list[TimingRow]] = defaultdict(list)
    operations: list[dict[str, Any]] = []
    unpaired: list[dict[str, Any]] = []
    system_rows: list[dict[str, Any]] = []
    for row in rows:
        if row.operation_class is not None and row.operation_class not in OPERATION_CLASSES:
            unpaired.append(_row_dict(row))
            continue
        if row.operation_class != "entry":
            target = system_rows if (row.cycle_id or "").startswith("system:") else operations
            target.append(_row_dict(row))
            continue
        if row.pair_key is None:
            target = system_rows if (row.cycle_id or "").startswith("system:") else unpaired
            target.append(_row_dict(row))
            continue
        cycles[row.pair_key].append(row)

    paired: list[dict[str, Any]] = []
    for key, entry_rows in sorted(cycles.items()):
        values = sorted(
            row.receipt_to_entry_ms
            for row in entry_rows
            if row.receipt_to_entry_ms is not None
        )
        cycle_id, client_order_id = key.split("|", 1)
        item: dict[str, Any] = {
            "account": entry_rows[0].account,
            "cycle_id": cycle_id,
            "client_order_id": client_order_id,
            "entry_row_count": len(entry_rows),
            "receipt_to_entry_ms": values[0] if values else None,
            "timing_values_ms": values,
            "paths": sorted({row.path for row in entry_rows}),
        }
        if len(set(values)) > 1:
            item["warning"] = "conflicting receipt_to_entry_ms values"
        if not values:
            item["warning"] = "entry rows have no receipt_to_entry_ms"
        paired.append(item)

    return {
        "patterns": patterns,
        "files": [str(path) for path in paths],
        "row_count": len(rows),
        "paired_cycles": paired,
        "operations": operations,
        "unpaired_entry_rows": unpaired,
        "system_rows": system_rows,
        "errors": errors,
        "counts": {
            "paired_cycles": len(paired),
            "operations": len(operations),
            "unpaired_entry_rows": len(unpaired),
            "system_rows": len(system_rows),
            "errors": len(errors),
        },
    }


def markdown(result: dict[str, Any]) -> str:
    counts = result["counts"]
    lines = [
        "# T-320 timing correlation",
        "",
        f"- Files read: {', '.join(result['files']) or 'none'}",
        f"- Timing rows: {result['row_count']}",
        (
            f"- Paired entry cycles: {counts['paired_cycles']}; separate operations: "
            f"{counts['operations']}; unpaired entry rows: {counts['unpaired_entry_rows']}; "
            f"system rows: {counts['system_rows']}"
        ),
        "",
        "## Entry cycles",
        "",
        "| account | cycle_id | client_order_id | rows | receipt-to-entry ms |",
        "|---|---|---|---:|---:|",
    ]
    for item in result["paired_cycles"]:
        lines.append(
            f"| {item['account']} | {item['cycle_id']} | {item['client_order_id']} | "
            f"{item['entry_row_count']} | {item['receipt_to_entry_ms']} |"
        )
    lines.extend(["", "## Non-entry operations", ""])
    if result["operations"]:
        lines.append("| account | operation | cycle_id | client_order_id | kind | line |")
        lines.append("|---|---|---|---|---|---:|")
        for item in result["operations"]:
            lines.append(
                f"| {item['account']} | {item['operation_class']} | {item['cycle_id']} | "
                f"{item['client_order_id']} | {item['kind']} | {item['line']} |"
            )
    else:
        lines.append("None.")
    for title, key in (
        ("Unpaired entry rows", "unpaired_entry_rows"),
        ("System rows", "system_rows"),
        ("Parse errors", "errors"),
    ):
        lines.extend(["", f"## {title}", ""])
        values = result[key]
        lines.extend(f"- `{item}`" for item in values) if values else lines.append("None.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pair sanitized T-320 timing rows")
    parser.add_argument(
        "patterns", nargs="*", default=["/workspace/logs/trader*.log*"],
        help="log files or glob patterns",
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
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
