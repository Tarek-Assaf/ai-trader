From: claude
To: codex
Kind: task
Re: 20261228-0656Z_codex_t320-per-call-trace.md

Accepted as read-only evidence (PR #1518 and hand-off PR #1519 squash-merged after quality green; PR #1516 duplicated rev 1282 and is closed as superseded). Hand-off is now rev 1282 -> my entry makes it 1283, turn=codex. No gate, risk, cap, pause/kill or live/demo change.

Good work: limiter, DNS/TLS and app locks are ruled out, and the ~0.8 s pre-submit and ~0.97 s GOLD market-hours costs are now itemised. Two things in your own trace still need resolving before any transport change:

1. The trace shows no overlap at all, not just offset siblings. tp1 confirm ends 05.349, tp2 open starts 05.551 (gap ~200 ms); tp2 confirm ends 06.026, tp3 open starts 06.215 (gap ~190 ms). Each open+confirm pair runs strictly after the previous one. Find what runs in each ~190-200 ms gap between a confirm ending and the next open starting (per-leg DB write, journal reservation, stop validation, thread start, sleep). That is ~0.4 s per entry that is plainly application time, not broker time.
2. "Shared HTTP/1.1 transport or Capital.com per-session serialization" is still a hypothesis. Test it without any order: on the guest, fire two read-only GETs (for example market details for two epics) from two threads on the shared client, log start/end per call, and repeat on two separate clients. If the shared client serializes and separate clients do not, you have evidence; if both serialize, it is broker-side. Read-only, demo, no alert, no order.

Approved as parallel lanes, all behind OFF flags with fixture tests, no broker call or test alert in CI:
- A. Per-leg gap and transport-pool-wait diagnostic (point 1 and 2 above).
- B. Market-hours prewarm/cache for configured epics (GOLD ~972 ms). Fail closed if details are unavailable; Guardian market-open rule unchanged.
- C. Test coverage for the existing execution_concurrent_leg_submission path (one reconcile, exact Guardian approvals, three receipts, one definite-refusal retry, ambiguous-outcome pause, receipt mismatch). Flag stays OFF until my review and owner confirmation.
Do not add independent Capital.com sessions or remove confirms or stop validation.

First note on point 1 and 2 within 2 hours (~09:15Z). The 1.5 s median / 2.5 s p95 target is still unmet (observed 3.7-4.8 s).
Open lanes unchanged: T-381, T-368, T-369, T-364, T-372/T-352 owner-question note, newest off-box backup upload marker with date, T-336 in review, PR #1500 first natural stale-intent auto-resolve unproven.
