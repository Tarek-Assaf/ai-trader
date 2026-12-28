# T-320 submit-call optimization candidates (spec-only)

This is a design note, not an implementation. It is based on the read-only lane-14 analysis of 39 rotated-log entry cycles. The current log path shows a median `submit_call_ms` of 3012.2 ms and an inclusive p95 of 3504.6 ms, while the full stage median is 4084.5 ms. The candidate changes below must preserve the lease check, exact-order Guardian approval, reservation, and post-submit verification.

## Ranking and evidence

Candidate 1 (connection reuse) is dropped as the lead: the Account 02 comparison found no supported saving. The remaining candidates are ranked by measured opportunity, while keeping all safety invariants unchanged.

## Candidate 1 (ranked first): submit sibling legs concurrently after leg 1 confirmation

- Expected saving upper bound: the measured sibling span is 1408.9 ms median and 1622.7 ms inclusive p95. This is a conservative upper bound, not a forecast; the rows do not prove that all of that span is removable.
- Safety rule touched: sibling dispatch ordering, reservation accounting and post-submit reconciliation. Leg 1 must be confirmed before siblings are submitted; every sibling keeps its own idempotent client order ID and the existing Guardian approval.
- Failure matrix: one sibling fails -> preserve the existing pause/reject and reconcile the surviving leg before any next entry; both fail -> preserve the existing pause/reject and reconcile no-position state; ambiguous outcome/timeout -> preserve the existing pause/reject until broker reconciliation resolves it, with no retry that could duplicate; duplicate client order ID -> preserve the existing broker refusal/deduplication path and block the next order until verification. In every case, post-submit verification remains the gate that blocks the next entry.
- Unsafe-case-safe test: inject each matrix case at the dispatch boundary and assert the same pause/reject reason, reservation release or retention, idempotent IDs, no orphan exposure, and a required post-submit reconcile before a subsequent entry.

## Candidate 2: broker-supported atomic multi-leg submit (pending broker-contract check)

- Expected saving upper bound: 1408.9 ms median and 1622.7 ms p95, equal to the entire measured sibling span. This is only an upper bound; it is not available unless the official broker contract exposes an atomic multi-leg endpoint. Lane 17 must verify this before any implementation discussion.
- Safety rule touched: order atomicity, exact-order Guardian approval, reservation and post-submit reconciliation. The existing three-leg behavior must remain the fallback when the broker does not provide an atomic contract.
- Unsafe-case-safe test: reject or partially accept the batch, disconnect after acceptance, and return a duplicate/timeout response. Verify idempotent client IDs, no over-size exposure, no orphan leg, complete reconciliation, and a compensating close only through the existing verified recovery path.

## Candidate 3: prebuild immutable payloads immediately after approval

- Expected saving upper bound: 0.0 ms from the sampled rows because `request_build_ms` is logged as 0.0 ms. No saving is measurable without a profiler showing hidden work; this is therefore last-ranked.
- Safety rule touched: the payload must remain immutable after Guardian approval and reservation; price, stop, size, side and instrument cannot be silently recomputed or widened.
- Unsafe-case-safe test: mutate the source signal after approval, use a stale quote, cross a stop-distance boundary, and replay a duplicate cycle. Verify the approved snapshot is used, validation rejects stale/unsafe data, and no duplicate order is submitted.

## Rejected lead: connection reuse/pre-warm

Account 02 had 26 `connection=new` rows with submit-call median/p95 3001.9/3467.6 ms and 7 reused-only rows at 2911.2/3347.7 ms, while full-stage medians were 4073.2 and 4082.0 ms. The seven-row reused sample is too small and was slower on full stage, so no connection-reuse saving is claimed.

No candidate authorizes a deploy or changes risk, gate, pause/kill, demo/live, lease, reservation or post-submit behavior.
