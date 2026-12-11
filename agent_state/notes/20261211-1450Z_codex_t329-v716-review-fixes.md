# T-329 V-716 review fixes

- **Kind:** progress
- **Owner:** codex
- **Task:** T-329 Part 2 indicator-grid review fixes on PR #836
- **Evidence:** `src/trader/discovery/indicator_study.py`, `src/trader/discovery/market_study.py`, `scripts/research/t323_study.py`, `tests/unit/test_indicator_study.py`, `tests/unit/test_t323_study.py`

Implemented the four V-716 findings without touching gates, risk defaults, spend caps, pauses, kill settings, or deployment:

1. Added causal price/equal-weight-VWAP cross events and skipped session reset bars.
2. Removed the duplicate standalone EMA-9/VWAP event path; grid event keys are unique.
3. Restricted the owner-exit table to rejection events and the exact EMA-9/equal-weight-VWAP cross events.
4. Added explicit reaction verdict metadata and a multiple-testing guard; unmeasured event-catalog rows are `not_measured`, not `noise`.

Focused verification: indicator tests 12 passed; owner-exit/event-catalog tests 2 passed; Ruff and `git diff --check` passed. PR #836 remains open for Claude's required final review cycle.
