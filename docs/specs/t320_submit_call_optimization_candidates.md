# T-320 submit-call optimization candidates (spec-only)

This is a design note, not an implementation. It is based on the read-only lane-14 analysis of 39 rotated-log entry cycles. The current log path shows a median `submit_call_ms` of 3012.2 ms and an inclusive p95 of 3504.6 ms, while the full stage median is 4084.5 ms. The candidate changes below must preserve the lease check, exact-order Guardian approval, reservation, and post-submit verification.

## Candidate 1: keep-alive transport and bounded pre-warm

- Expected saving: not measurable from this sample. On Account 02, the 26 `connection=new` rows had `submit_call_ms` median/p95 3001.9/3467.6 ms; the 7 reused-only rows had 2911.2/3347.7 ms, a 90.7 ms median difference. Full stage totals were 4073.2/4752.2 ms versus 4082.0/4607.4 ms, so the reused group was not faster overall. Seven reused rows are too few to support a savings claim.
- Safety rule touched: none in the decision path; transport reuse must never bypass authentication, lease ownership, Guardian approval, reservation, or post-submit verification. A pre-warm may refresh a session only through the existing authenticated client path.
- Unsafe-case-safe test: expire or invalidate the session, force a connection reset and a 401/429, then verify one bounded refresh/retry, no duplicate order, no skipped Guardian/reservation, and a failed pre-warm never blocks the normal safe refusal path.

## Candidate 2: broker-supported atomic multi-leg submit

- Expected saving: the observed two sibling legs consume a median 1408.9 ms (p95 1622.7 ms) after the first leg. A broker-supported atomic batch could remove part of that serial sibling cost, but the saving is only a hypothesis until the broker contract is verified.
- Safety rule touched: order atomicity, exact-order Guardian approval, reservation and post-submit reconciliation. The existing three-leg behavior must remain the fallback when the broker does not provide an atomic contract.
- Unsafe-case-safe test: reject or partially accept the batch, disconnect after acceptance, and return a duplicate/timeout response. Verify idempotent client IDs, no over-size exposure, no orphan leg, complete reconciliation, and a compensating close only through the existing verified recovery path.

## Candidate 3: prebuild immutable payloads immediately after approval

- Expected saving: at most the measured `request_build_ms` contribution (currently logged as 0.0 ms in the sampled leg rows); no meaningful saving is claimed until a profiler finds non-zero build work.
- Safety rule touched: the payload must remain immutable after Guardian approval and reservation; price, stop, size, side and instrument cannot be silently recomputed or widened.
- Unsafe-case-safe test: mutate the source signal after approval, use a stale quote, cross a stop-distance boundary, and replay a duplicate cycle. Verify the approved snapshot is used, validation rejects stale/unsafe data, and no duplicate order is submitted.

No candidate authorizes a deploy or changes risk, gate, pause/kill, demo/live, lease, reservation or post-submit behavior.
