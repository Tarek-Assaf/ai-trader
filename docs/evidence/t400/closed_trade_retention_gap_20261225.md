# T-400 / F3 closed-trade retention gap

## Scope and method

This is a read-only check of the active ESXi guest `192.168.255.1` and its
per-account PostgreSQL databases. The boundary used by the previous F3 review was
`2026-12-22T04:06:00Z` (Unix boundary `1797912360`). Queries used a read-only
PostgreSQL transaction; no table, broker, control, or runtime state was changed.

Collection window: `2026-12-25T16:26:53Z` to `2026-12-25T16:27:02Z`.

## Finding

Closed trades did occur after the F3 artifact's end (`2026-12-22T04:06:07Z`). The
database retained them, but the weekly export was not rerun, so the artifact's
absence of newer rows was an export freshness gap, not evidence of no trades.

| Database/account | Retained closed rows since boundary | First close | Last close |
|---|---:|---|---|
| `trader` / Account 01 | 59 | 2026-12-22 04:11:24.817 UTC | 2026-12-24 16:05:54.524 UTC |
| `trader_02` / Account 02 | 42 | 2026-12-22 04:11:24.809 UTC | 2026-12-23 23:03:06.024 UTC |

The audit log had 59 `trade_result` events for Account 01 and 42 for Account 02
over the same boundary. Account 02 additionally had eight `guardian_veto` events:
one `order outcome requires reconciliation; do not retry` and seven `broker state
mismatch`. Both accounts had 21 `risk.decision` rows, all with `approved: true`
and `rules_checked: ["market_open"]` in this window. These values are reported as
retained; no cause is inferred beyond the recorded reason.

## Export added

`scripts/export_trade_retention.py` now provides a repeatable, read-only export for
both account databases. It writes `summary.json`, `summary.md`, and one JSON file
per account, including closed-trade rows and refusal/veto events since an explicit
UTC boundary. Missing database URLs or read errors are reported as `unavailable`,
never as zero. It does not submit orders, alter controls, or write to PostgreSQL.

Example on the VM (credentials supplied by the existing environment, not printed):

```sh
python scripts/export_trade_retention.py \
  --since 2026-12-22T04:06:00Z \
  --output-dir /workspace/state/evidence/t400
```

## Verification

- `python -m ruff format scripts/export_trade_retention.py tests/test_export_trade_retention.py`
- `python -m ruff check scripts/export_trade_retention.py tests/test_export_trade_retention.py`
- `PYTHONPATH=src python -m pytest -q tests/test_export_trade_retention.py` -> 3 passed
- `git diff --check` passed
