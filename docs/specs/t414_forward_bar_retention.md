# T-414: forward-only natural-alert bar retention

## Purpose

Retain the next 60 seconds of *observed* one-minute bars for each natural alert so the first-minute adverse-move study can join the alert to forward market evidence. This is an additive research record; it does not affect entries, exits, risk, pauses, gates, or broker calls.

## Contract

- A window is keyed by alert id and carries account id, instrument, signal timestamp, and a state of `blocked` or `executed`.
- Only bars observed after the signal and within the 60-second horizon are accepted.
- The writer accepts only `forward` observations. Backfill and synthetic bars are rejected.
- Duplicate timestamps are idempotent. Out-of-order timestamps are rejected.
- The snapshot exposes the accepted bars, observed coverage, and explicit missing-data flags. It never fills a gap.
- A caller must finalize the window with the observed end time; a window with no forward bar is marked missing rather than inferred.
- This module is deliberately not wired into the broker or hot path. A later integration may attach it to the existing natural-alert recorder after review and a real owner-authorized deployment.

## Acceptance criteria

1. Unit tests cover blocked/executed states, 60-second horizon, source rejection, duplicate/out-of-order handling, and missing-data flags.
2. The result is deterministic JSON-safe data with no secrets.
3. No broker, order, risk, gate, cap, pause/kill, live/demo or deployment behavior changes.
