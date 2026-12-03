# T-222 feed reliability and decision audit

## Scope and safety

This change was prepared in an isolated checkout from `origin/main`. The running
Pod was not modified, restarted, or given new credentials, and no broker order
was placed. The patch is paper-safe and leaves the existing live-trading gates
unchanged.

## Changes implemented

- Capital.com JSON keepalive now runs every 45 seconds, inside the observed
  two-to-three-minute idle-close window.
- WebSocket updates are queued immediately and persisted by the recorder worker
  in bounded batches. The receive callback no longer performs Parquet writes or
  backfill work.
- Every Tai decision now journals the closed bar's canonical OHLC, market flags,
  timeframe, volume, reason, action, and a deterministic SHA-256 fingerprint.
  This makes a screenshot/replay bar directly comparable to the live decision.
- Focused regression tests cover the keepalive bound, a ten-minute quiet-socket
  soak with pings no more than 60 seconds apart, queued recorder draining,
  invalid drain limits, deterministic decision audit fields, and parity between
  a screenshot-shaped 3M bar and the equivalent recorder-built bar.

## Verification

- `python -m compileall -q src tests`: passed.
- `git diff --check`: passed.
- Focused pytest execution was attempted but cannot run in this checkout because
  the dev environment is not installed (`pytest` is unavailable). CI or a
  checkout with `uv sync --extra dev` must run the focused tests before merge.

The two review-requested tests are `test_keepalive_soak_sends_json_ping_at_most_sixty_seconds_apart`
and `test_screenshot_bar_and_live_builder_have_identical_decision_audit`.

## Remaining operational check

After deployment, observe the existing health and journal endpoints for one
market-open interval. The expected result is no repeated two-to-three-minute
`ConnectionClosedError` cycle, no receive-thread lag caused by Parquet writes,
and one decision audit event per evaluated closed 3M bar. This is a read-only
verification; it does not authorize orders or configuration changes.

