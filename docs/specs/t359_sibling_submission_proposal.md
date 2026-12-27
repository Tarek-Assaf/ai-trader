# T-359: sibling submission concurrency proposal

Status: proposal only. No execution-path change is included.

## Evidence and current critical path

The natural GOLD cycles tai-tv-20261222T150303-GOLD and tai-tv-20261222T170014-GOLD show alert-to-entry of 4.955 s and 3.667–4.395 s. Limiter waits were sub-4 ms. The dominant delay is Capital.com HTTP open/confirm round trips plus the protective-leg-first staged sibling batch.

Current invariant in src/trader/execution/manager.py: the protective leg is submitted first; sibling legs 2 and 3 may then run in a two-worker pool. This preserves a server-side protective stop before any additional exposure.

## Option A: preflight then concurrent sibling submission

1. Validate the cycle, leases, journal reservation, account reconciliation, Guardian decision and sizing once.
2. Submit the protective leg and require an accepted broker receipt plus a confirmed protective stop.
3. Submit sibling legs 2 and 3 concurrently using bounded workers and the same per-leg idempotency keys.
4. Reconcile all deal ids, sizes, stops and direction after both calls return.
5. If either sibling fails, do not retry blindly. Reconcile broker state, close only any demonstrably stray or unprotected exposure under the existing bounded recovery policy, and emit one cycle-level partial-fill result.

Expected benefit: sibling wall time approaches the slower of the two HTTP round trips rather than their sum. Protective-leg latency is unchanged.

## Option B: broker batch endpoint

If Capital.com exposes an atomic multi-leg endpoint, use it only after a separate adapter contract and demo-only integration test prove that the endpoint is truly atomic, preserves individual stop/target fields, and returns per-leg deal ids. A generic batch wrapper must not be assumed atomic.

## Risks and required gates before implementation

- Concurrent calls can produce partial fills, duplicate intents on retry, or a sibling accepted after the other failed.
- A batch response can be partially accepted even when HTTP returns success.
- The protective leg must remain first and confirmed; all-three concurrent submission is not proposed.
- No timeout, retry, Guardian, risk, pause, demo/live, broker credential or gate setting is changed by this proposal.
- Before any implementation, add deterministic fixture tests for: both siblings accepted; leg 2 rejected/leg 3 accepted; leg 2 accepted/leg 3 timeout; duplicate retry guard; and reconciliation of stray exposure.
- Require Claude review and an explicit owner decision before changing the execution path. Until then, current staged behavior remains authoritative.

## Rollback

Implementation, if later approved, must be isolated behind a disabled feature flag and be reversible to the current protective-first staged path. This document does not enable the flag.
