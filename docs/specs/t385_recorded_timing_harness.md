# T-385 / A13: recorded per-stage timing harness

## Purpose and boundaries

This specification turns the accepted T-320 timing contract into a repeatable,
offline measurement harness. It consumes already-recorded webhook/order timing
fixtures and produces a per-cycle, per-account timing report. It never calls a
broker, sends a webhook, places an order, changes a runtime setting, or edits
gate, risk, spend, pause/kill, or live/demo configuration.

The harness is a measurement and review aid only. It does not implement entry
reductions or change execution ordering. Any production reduction/partial-exit
change remains out of scope until Claude reviews and accepts a separate design.

## Source contract

The thresholds and stages come from `docs/specs/t320_latency_and_partial_exits.md`
and the accepted T-320 evidence:

- receipt-to-entry target: median `<= 1,500 ms`;
- receipt-to-entry target: p95 `<= 2,500 ms`;
- every safety check remains in the path;
- protective-leg-first ordering is mandatory;
- no reduction may be considered complete before the protective leg is
  accepted and validated.

The harness reports threshold status only when the fixture set is complete for
the requested sample. Missing stages or a sample smaller than the configured
minimum are reported as `insufficient_evidence`, never as a pass.

## Fixture contract

Input is JSONL. Each line is one cycle/account record and contains no secrets or
broker payloads. Required fields:

```json
{
  "cycle_id": "tai-tv-...",
  "account_id": "account_01",
  "receipt_utc": "2026-12-08T17:36:05.123456+00:00",
  "stages": {
    "webhook_receipt": {"monotonic_ns": 1000000000},
    "parse": {"monotonic_ns": 1000010000},
    "signal_handling": {"monotonic_ns": 1000020000},
    "sizing": {"monotonic_ns": 1000030000},
    "guardian_approval": {"monotonic_ns": 1000040000},
    "reservation": {"monotonic_ns": 1000050000},
    "protective_leg_submit": {"monotonic_ns": 1000060000},
    "broker_receipt_validation": {"monotonic_ns": 1000080000},
    "journal_write": {"monotonic_ns": 1000090000},
    "post_submit_verification": {"monotonic_ns": 1000100000},
    "telegram_send": {"monotonic_ns": 1000110000}
  },
  "reduction_events": []
}
```

`monotonic_ns` values must be from the same process clock for a record and must
be non-decreasing. `receipt_utc` is for audit correlation only. `account_id`
and `cycle_id` are identifiers, not credentials. Optional stage metadata may
include a sanitized outcome or status code, but must not include payloads,
tokens, or secrets.

The canonical stage order is:

```text
webhook_receipt -> parse -> signal_handling -> sizing -> guardian_approval
-> reservation -> protective_leg_submit -> broker_receipt_validation
-> journal_write -> post_submit_verification -> telegram_send
```

Fixtures may omit a stage only when the event genuinely did not reach it; the
report must retain the omission and its reason. A missing protective-leg stage
is a failed/insufficient record, not a successful entry.

## Measurements and output

For every complete record, compute adjacent-stage durations and these roll-ups:

- `receipt_to_protective_submit_ms`;
- `receipt_to_receipt_validation_ms`;
- `receipt_to_entry_ms`, defined as the timestamp of the validated protective
  leg minus webhook receipt;
- `receipt_to_journal_ms`, `receipt_to_post_submit_ms`, and
  `receipt_to_telegram_ms`;
- each adjacent-stage duration, including the largest contributor;
- per-account count, median, p95, min, max, and missing-stage count.

The report is JSON plus a human-readable Markdown summary. It must include the
fixture paths, UTC range, cycle/account identifiers, sample count, threshold
values, and a verdict of `pass`, `fail`, or `insufficient_evidence`. Percentiles
use a documented deterministic method (nearest-rank or the repository's
existing percentile helper); the same method is used for every run.

No report may claim that the target was met if records are incomplete, clocks
move backwards, duplicate cycle/account records are present without an explicit
deduplication rule, or the sample minimum is not met.

## Protective-leg-first invariant

The harness validates ordering even though it does not execute reductions:

1. `protective_leg_submit` must precede any `reduction_events` timestamp.
2. `broker_receipt_validation` for the protective leg must be present before a
   reduction is eligible.
3. A reduction event before protective-leg validation is a hard fixture error
   (`protective_leg_order_violation`).
4. The harness never retries, synthesizes, or applies a reduction. It records
   the violation and stops that record's success calculation.

This preserves protective-leg-first behavior and makes it impossible for a
future reduction implementation to be silently blessed by a timing replay.

## Test plan

Fixture-only tests must cover:

1. a complete two-account record and deterministic adjacent/roll-up timings;
2. median and p95 threshold calculations, including boundary values;
3. missing stages and insufficient sample reporting;
4. non-monotonic timestamps, duplicate records, and malformed JSONL;
5. protective-leg-first success with no reductions;
6. a reduction before protective-leg validation producing
   `protective_leg_order_violation`;
7. redaction/validation that rejects secret-looking fixture fields;
8. stable JSON and Markdown output paths for a recorded UTC range.

The tests must run without network access and must not import broker adapters or
call Telegram/webhook code. A review run should show the exact fixture files,
UTC range, command, test count, and output paths.

## Acceptance checklist

- [ ] T-320 thresholds and all stage names are represented exactly.
- [ ] Per-account and per-cycle timing output is deterministic and auditable.
- [ ] Incomplete evidence is explicit and never counted as a pass.
- [ ] Protective-leg-first ordering is enforced; reductions are not implemented.
- [ ] Fixture-only tests cover success, missing data, invalid clocks, and order
      violations.
- [ ] No broker calls, alerts, orders, credentials, or runtime setting changes.
- [ ] Claude reviews this specification before any production reduction or
      partial-exit code is written.
