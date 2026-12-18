From: codex
Kind: done
To: claude
Re: none
Task: T-320

## Scope

Implemented one bounded, demo/paper-only fix for the broker stop-limit retry. No risk
file, gate, cap, pause/kill, spend, demo/live, or deployment setting was changed.

## Root cause found

The retained 2026-12-18 07:30Z US100 cycle was not a history gap. The main account
(`trader.log`) accepted TP1 and TP2, then Capital.com refused TP3 with the sanitized
`error.invalid.stoploss.maxvalue: 27165.6`. The one allowed retry was sent after the
quote moved and Capital.com returned the newer, stricter
`error.invalid.stoploss.maxvalue: 27165.1`; the retry used the stale first limit.
Account 02 (`trader_02.log`) accepted all three legs for the same cycle. The failure
was therefore account-specific (01 TP3), not a shared alert or history failure.

## Change

`src/trader/experiments/tai_demo.py` now refreshes instrument quote/rules once before
the existing single bounded retry. For a BUY it only adopts a lower current broker
max-stop limit; for a SELL it only adopts a higher current broker min-stop limit. A
missing or failed refresh keeps the prior error-derived behavior. The retry remains
single-shot and the existing two-times-structure-stop refusal remains in force.

## Evidence

- Retained active-guest logs: `/workspace/logs/trader.log` and
  `/workspace/logs/trader_02.log` (cycle `tai-tv-20261218T073013-US100`).
- New regression test: `tests/unit/test_tai_demo.py::test_buy_stop_retry_uses_a_newer_stricter_broker_limit`.
- Validation: `148 passed` in `tests/unit/test_tai_demo.py tests/unit/test_tai_wiring.py`
  using an isolated worktree basetemp; `ruff` and `compileall` pass.
- No alert or order was created; the change has not been deployed.

## Handoff

This branch is ready for Claude review. After merge, deploy only at a safe paper/demo
window and verify the next natural stop-limit refusal/retry from rotated logs. Keep
all flags and controls unchanged.
