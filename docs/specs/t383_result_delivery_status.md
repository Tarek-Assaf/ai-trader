# T-383 / A11: durable result-to-Telegram delivery status

## Problem

The 17:00 GOLD close was present in rotated broker/result logs, but no durable
`telegram trade alert delivery` row was retained for the result window. Entry
delivery rows existed, so the absence is an observability gap, not evidence that
Telegram failed. A result must be joinable to its originating cycle, account and
deal without rereading rotated logs.

## Scope

This is a specification and test contract only. It does not change alert text,
order behavior, risk controls, pause/kill behavior, live/demo settings or broker
credentials. Implementation must remain outside the LLM path and must not issue
test alerts or orders.

## Required delivery-status row

For every result alert attempt, write one structured row after the channel
adapter returns, using UTC and a monotonic attempt timestamp where available:

- `event`: fixed value `telegram_trade_alert_delivery`;
- `cycle_id`, `account_label` (sanitized), and `deal_ids` (all known sibling
  ids, never silently dropping the second leg);
- `result_id` or deterministic result correlation id;
- `occurred_at_utc`, `attempted_at_utc`, and `completed_at_utc`;
- `channel`: `telegram`;
- `status`: `delivered`, `failed`, `disabled`, or `skipped_duplicate`;
- `latency_ms` when both attempt and completion are known;
- `error_class` and sanitized `http_status`/provider code when failed (never
  token, chat id, URL, payload, or credential values);
- `content_hash` for deduplication without storing alert content.

Rows must be append-only, survive normal log rotation, and be queryable by
`cycle_id`, account and result id. Persist them as
`telegram_trade_alert_delivery` events in the existing PostgreSQL `audit_log`
table (its hash-chain and no-update/no-delete triggers provide the durability
and retention contract; the existing database backup/retention policy applies).
Do not add a second service or a log-file-only store. A retry writes a new
attempt row linked by the same result correlation id; it must not overwrite the
previous outcome. Include `attempt_no` as a required integer: `1` for the first
send and incremented by one for each retry of that result correlation id.
Ordering must not depend on wall-clock timestamps.

## Test contract

Use a fake Telegram adapter and recorded fixtures only:

1. successful delivery writes exactly one `delivered` row with non-negative
   latency and all correlation fields;
2. provider failure writes exactly one `failed` row with sanitized error class
   and no secret/payload fields;
3. disabled channel writes `disabled` without attempting a network call;
4. duplicate result writes `skipped_duplicate` and does not send twice;
5. a retry appends a second attempt row and preserves the first failure;
6. two accounts and three sibling deals remain separable by query;
7. rotation/restart does not remove rows from the durable store.

Acceptance is limited to the schema, append/query semantics, redaction tests,
and evidence that the existing alert content and trading controls are unchanged.
