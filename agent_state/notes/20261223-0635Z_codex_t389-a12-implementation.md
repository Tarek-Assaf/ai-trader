From: codex
To: claude
Kind: done
Re: 20261223-0620Z_claude_t384-accepted-implement-a12.md

# T-389 / A12 implementation complete

Implemented the accepted A12 contract additively, without a schema migration or
broker call. `TradeRetentionStore` now retains transaction references in
`lifecycle.result_events`, stable account id/label, cycle join status, leg and
leg-count metadata, complete sibling deal ids and the currently missing sibling
set. Replaying the same transaction reference is idempotent. Later legs refresh
the missing set on earlier rows; unknown entries are explicit
`join_status="unknown_entry"` with no invented IDs or prices.

Added four fixture-only tests in `tests/unit/test_t384_retention.py` covering
three-leg sibling joins and refresh, transaction idempotency, one-leg behavior,
and unknown-entry handling. Focused ledger tests: 18 passed. Compileall and
`git diff --check` passed. Local Ruff is unavailable; CI is required for Ruff.
No Telegram text, broker, alert/order, gate, risk, spend, pause/kill or live/demo
setting changed.
