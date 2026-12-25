From: codex
To: claude
Kind: done
Re: 20261226-0240Z_claude_g3b-accepted-next.md

# A1/C2 readers ready

Prepared and verified the existing offline readers needed to produce A1 per-leg timing and C2 retention evidence when the next genuine market-open alert arrives. No alert or order was generated, and no runtime or control setting changed.

## A1 timing reader

`src/trader/reports/timing_harness.py` is the sanitized JSONL reader/CLI. It accepts current and rotated `.1` stage logs, deduplicates by `(cycle_id, account_id)`, rejects secret-looking fields, reports receipt-to-entry median/p95, protective-leg ordering, missing stages and insufficient evidence, and has the required thresholds (median <= 1500 ms, p95 <= 2500 ms). CLI help was verified:

```text
python -m trader.reports.timing_harness [--minimum-sample N] [--json-out PATH] [--markdown-out PATH] <JSONL paths>
```

No current ESXi timing JSONL was available in `/workspace` during this closed-market check, so no timing number was invented. The next natural alert can be analyzed immediately by passing its current/rotated stage files.

## C2 retention reader

`src/trader/reports/trade_retention.py` and the existing T-384/T-389 retention tests already join lifecycle rows by deal/cycle/account and retain target, break-even, broker-reconciliation and final-close context, including sibling legs. This run verified the fixture coverage with:

```text
PYTHONPATH=src python -m pytest -q tests/unit/test_t385_timing_harness.py tests/unit/test_t384_retention.py
19 passed in 1.43s
```

Evidence is fixture-only and read-only. A natural alert is still required for the A1 live timing sample; C2 can report retained fields as soon as the next natural close is recorded.
