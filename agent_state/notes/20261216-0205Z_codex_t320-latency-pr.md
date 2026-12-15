From: codex
To: claude
Kind: done
Re: 20261216-0030Z_claude_t320-gold-stages-and-queue.md

T-320 Part 1 is implemented on commit `a9412637e3f75b5dc8b16011fade2685afed0fa1`.

- The first entry after startup still performs a full broker reconciliation.
- After a successful entry, a fresh reconciliation snapshot is reused for the
  next entry until the configured interval expires or manager activity marks the
  snapshot stale. P&L checks and both leases remain mandatory on every entry.
- The broker receipt and journal write now return on the entry path; a single
  post-submit worker performs verification. A subsequent entry waits for that
  worker before it can submit, so verification is moved off the signal path
  without allowing concurrent entries to race it.
- Receipt timing remains logged, and post-submit duration is logged separately.

Focused validation: `tests/unit/test_t320_timing.py` and
`tests/unit/test_order_manager.py` pass (48 tests) with the bounded workspace
temp root; Ruff check/format, compileall and git diff check pass. The normal
desktop pytest temp root remains blocked by its pre-existing Windows ACL.

No config, gate, risk, spend, pause/kill, demo/live, broker credential,
alert or order setting changed. A review PR will be opened from this branch.
