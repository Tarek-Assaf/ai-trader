# T-320 submit-call optimization candidates (spec-only)

This is a design note, not an implementation. It is based on the read-only lane-14 analysis of 39 rotated-log entry cycles. The current log path shows a median `submit_call_ms` of 3012.2 ms and an inclusive p95 of 3504.6 ms, while the full stage median is 4084.5 ms. The candidate changes below must preserve the lease check, exact-order Guardian approval, reservation, and post-submit verification.

## Ranking and evidence

Candidate 1 (connection reuse) is dropped as the lead: the Account 02 comparison found no supported saving. The remaining candidates are ranked by measured opportunity, while keeping all safety invariants unchanged.

## Candidate 1 (ranked first): submit sibling legs concurrently after leg 1 confirmation

- Expected saving upper bound: the measured sibling span is 1408.9 ms median and 1622.7 ms inclusive p95. This is a conservative upper bound, not a forecast; the rows do not prove that all of that span is removable.
- Safety rule touched: sibling dispatch ordering, reservation accounting and post-submit reconciliation. Leg 1 must be confirmed before siblings are submitted; every sibling keeps its own idempotent client order ID and the existing Guardian approval.
- Failure matrix: one sibling fails -> preserve the existing pause/reject and reconcile the surviving leg before any next entry; both fail -> preserve the existing pause/reject and reconcile no-position state; ambiguous outcome/timeout -> preserve the existing pause/reject until broker reconciliation resolves it, with no retry that could duplicate; duplicate client order ID -> preserve the existing broker refusal/deduplication path and block the next order until verification. In every case, post-submit verification remains the gate that blocks the next entry.
- Unsafe-case-safe test: inject each matrix case at the dispatch boundary and assert the same pause/reject reason, reservation release or retention, idempotent IDs, no orphan exposure, and a required post-submit reconcile before a subsequent entry.

### Lane 19 measurement protocol (required before any future implementation claim)

This protocol is evidence-only. It does not authorize implementation or deployment and it must not be used to claim a saving from the current lane-14/lane-15 sample.

1. **Rows and fields.** Capture complete, non-ambiguous entry cycles for each account and instrument, with these existing span fields from the timing correlation record: `submit_call_ms`, `first_leg_confirm_ms` (the first-leg submit-to-confirm span), `sibling_span_ms` (last sibling confirmation minus the first-leg confirmation), and `full_stage_ms` (entry start through final post-submit verification). Exclude cycles with missing fields, retries, reconnects, broker ambiguity, rejected entries, or manual intervention; report excluded-row counts.
2. **Minimum sample.** Require at least **30 complete before rows and 30 complete after rows per account per instrument** (60 rows per account if US100 and GOLD are both evaluated). Thirty is the minimum because lane 15's 7-row reused sample was too small and reversed the full-stage conclusion; it supplies a practical minimum for a stable median while keeping the evidence collection bounded. A result with fewer rows is `insufficient_sample`, not a saving.
3. **Matched comparison.** Compare before and after within the same market-hours bucket (for example, the same Riyadh session/open-window bucket) and separately for each instrument; do not pool US100 and GOLD or mix different market buckets. Use medians and inclusive p95s for all four fields, report account-level values separately, and preserve the raw cycle IDs and timestamps for audit.
4. **Acceptance rule.** Candidate 1 may be considered supported only if, for **both accounts and every evaluated instrument**, the after median for `sibling_span_ms` and `full_stage_ms` is lower than before, `full_stage_ms` does not regress at inclusive p95, and the full-stage median saving is strictly greater than the lane-15 noise threshold of **90.7 ms**. `submit_call_ms` and `first_leg_confirm_ms` must also be reported; they are diagnostic and cannot be silently omitted.
5. **Stop/reject rule.** Stop the candidate and mark it `rejected_by_measurement` if any account/instrument has fewer than 30 complete rows, if the median `full_stage_ms` saving is **≤ 90.7 ms**, if `sibling_span_ms` does not improve, if full-stage p95 regresses, or if any safety assertion fails (duplicate ID, orphan leg, missing reconciliation, or next-entry-unblocked-before-reconcile). No implementation or deploy follows a rejected or insufficient result.

### Lane 20 safety test plan (required before a candidate-1 implementation is proposed)

This is a test plan only; it adds no implementation and does not authorize deployment. Each test must assert the journal sequence and the next-entry gate, not merely an exception type.

| Unsafe case | Expected journal rows/state | Existing test file |
| --- | --- | --- |
| Duplicate deal reference returned for a sibling | The original cycle keeps its `reserved` row and one `submitted` row per unique client order ID; the duplicate is recorded as a rejected/deduplicated outcome, no second `submitted` row is created, and the cycle remains reconciliation-blocked until the broker snapshot is verified. | `tests/unit/test_capital_com_broker.py` plus journal assertions in `tests/unit/test_execution_journal.py` |
| Orphan leg after one sibling fails | The confirmed leg retains `submitted`/`confirmed`; the failed sibling records a refusal/failure outcome; the cycle records `reconcile_required` (or the existing equivalent), and no next-cycle reservation is accepted before reconciliation. | `tests/unit/test_execution_reconciliation.py` and `tests/unit/test_order_manager.py` |
| Partial fill of one sibling | The filled quantity/deal remains in its `submitted`/`confirmed` record, the unfilled sibling is explicitly failed or pending, and the cycle is held in reconciliation with no implicit retry or size expansion. | `tests/unit/test_capital_com_broker.py` and `tests/unit/test_execution_reconciliation.py` |
| Reconnect or timeout during the sibling batch | Existing submitted/confirmed rows remain; the ambiguous sibling gets an `ambiguous`/`reconcile_required` outcome, no retry is emitted automatically, and the pause/reject latch blocks a subsequent entry until a fresh broker reconciliation completes. | `tests/unit/test_order_manager.py` and `tests/unit/test_execution_journal.py` |
| Next entry attempted before reconcile completes | The next cycle has no `reserved` or `submitted` row and returns the existing pause/reject reason; only after reconciliation clears the gate may a new reservation row be written. | `tests/unit/test_order_manager.py` and `tests/unit/test_execution_journal.py` |

The implementation must preserve one idempotent client order ID per leg, never submit a sibling before leg 1 confirmation, and never use a compensating close or retry outside the existing verified recovery path. A failing safety test rejects the candidate regardless of any timing improvement.

### Lane 21 gap analysis (existing coverage only)

The four named test files were searched without adding tests. No lane-20 case currently asserts the complete candidate-1 journal sequence **and** the next-entry gate in one test. Existing coverage is therefore partial or missing as follows:

| Lane-20 case | Status | Existing evidence | Gap |
| --- | --- | --- | --- |
| Duplicate deal reference | **partial** | `test_ambiguous_open_cannot_be_retried_with_same_client_order_id`; `test_duplicate_trigger_never_submits_twice` | No single test ties the duplicate-deal journal row to the blocked next-entry assertion. |
| Orphan leg after one sibling fails | **partial** | `test_batch_mixed_outcomes_classify_every_real_leg_row`; `test_real_capital_batch_mixed_lease_loss_skips_reconcile` | The batch classification and reconcile skip are separate; the next-entry gate is not asserted for this exact orphan case. |
| Partial fill of one sibling | **missing** | `test_normal_exit_and_partial_close_allow_next_cycle` covers a normal partial close, not a sibling partial fill | No test records filled/unfilled sibling rows and blocks the next entry until reconciliation. |
| Reconnect/timeout mid-batch | **partial** | `test_timeout_after_acceptance_polls_and_does_not_retry`; `test_accepted_timeout_can_be_matched_and_resumed_without_resubmission` | Single-order timeout recovery is covered, but the sibling-batch journal sequence and next-entry gate are not combined. |
| Next entry before reconcile | **partial** | `test_recent_or_partially_attributed_ambiguous_intent_stays_paused`; `test_unresolved_order_pauses_as_mismatch_even_when_the_broker_limits_activity_to_a_day` | The generic ambiguous-intent gate is covered, but not with all candidate-1 sibling outcomes and rows. |

Missing candidate-specific test names (names only):

- `test_candidate1_duplicate_deal_reference_blocks_next_entry_until_reconcile`
- `test_candidate1_orphan_leg_after_sibling_failure_blocks_next_entry`
- `test_candidate1_partial_fill_records_filled_and_unfilled_legs`
- `test_candidate1_reconnect_mid_batch_marks_ambiguous_and_blocks_next_entry`
- `test_candidate1_next_entry_rejected_before_reconcile`

### Lane 23 characterization result and future partial-fill contract

Lane 23 removes the hand-set pause from the duplicate-deal and orphan-leg tests and lets
`OrderManager.reconcile()` derive the state from the journal rows. The current sequential
path does not pause from the duplicate-deal rows, and the candidate-specific assertions are
therefore strict `xfail`s with reason `candidate 1 not implemented: no pause from sibling
journal state`; no production behavior is added to make them pass. The orphan-leg test keeps
the `submitted`/`rejected`/`ambiguous` rows and checks that a next entry is blocked only if
reconciliation itself latches the pause.

When a real partial-fill contract is implemented, the characterization test must assert these
fields for every sibling leg and for the cycle summary before allowing another entry:

- `filled_size`: the broker-confirmed quantity actually filled for that leg;
- `unfilled_size`: the requested quantity minus the filled quantity, explicit even when zero;
- `deal_id`: the broker deal reference for the filled leg, with no sibling ID reused;
- the cycle remains reconciliation-blocked until all filled and unfilled sibling outcomes are
  broker-reconciled, with no implicit retry or size expansion.

## Candidate 2: broker-supported atomic multi-leg submit (not available in the documented contract)

- Official contract checked in lane 17: [Capital.com Public API](https://open-api.capital.com/). The position-create documentation says, “When opening a position using the `POST /positions` endpoint…” and defines a single request with one direction, epic, size and stop/profit fields, returning one deal reference. Confirmation is a separate `GET /confirms/{dealReference}` operation; `affectedDeals` can report multiple broker-created deals after confirmation, but it is not a batch-submit request.
- No documented atomic/bulk multi-leg position-create endpoint was found in the official REST documentation. Candidate 2 is therefore **not an available API capability** and must not be implemented as a speculative request. The 1408.9 ms median / 1622.7 ms p95 figure remains only an opportunity bound, not a usable saving.
- Safety rule touched: do not replace the verified sibling-leg flow with an undocumented bulk endpoint. The existing three-leg behavior remains the only supported fallback, preserving exact-order Guardian approval, reservation and post-submit reconciliation.
- Unsafe-case-safe test: if Capital.com later documents a batch contract, require explicit request/response evidence before implementation; test reject/partial acceptance, disconnect after acceptance, duplicate/timeout response, idempotent client IDs, no over-size exposure, no orphan leg, complete reconciliation and compensating close only through the existing verified recovery path.

## Candidate 3: prebuild immutable payloads immediately after approval

- Expected saving upper bound: 0.0 ms from the sampled rows because `request_build_ms` is logged as 0.0 ms. No saving is measurable without a profiler showing hidden work; this is therefore last-ranked.
- Safety rule touched: the payload must remain immutable after Guardian approval and reservation; price, stop, size, side and instrument cannot be silently recomputed or widened.
- Unsafe-case-safe test: mutate the source signal after approval, use a stale quote, cross a stop-distance boundary, and replay a duplicate cycle. Verify the approved snapshot is used, validation rejects stale/unsafe data, and no duplicate order is submitted.

## Rejected lead: connection reuse/pre-warm

Account 02 had 26 `connection=new` rows with submit-call median/p95 3001.9/3467.6 ms and 7 reused-only rows at 2911.2/3347.7 ms, while full-stage medians were 4073.2 and 4082.0 ms. The seven-row reused sample is too small and was slower on full stage, so no connection-reuse saving is claimed.

No candidate authorizes a deploy or changes risk, gate, pause/kill, demo/live, lease, reservation or post-submit behavior.
