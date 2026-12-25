#!/usr/bin/env python3
"""Print a read-only metadata health report for the research data lake."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from trader.data.lake_health import inspect_lake


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check Parquet lake coverage without reading rows or writing data"
    )
    parser.add_argument("--lake", type=Path, default=Path("/workspace/data/lake"))
    args = parser.parse_args()
    report = inspect_lake(args.lake)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "healthy" else 1


if __name__ == "__main__":
    raise SystemExit(main())
