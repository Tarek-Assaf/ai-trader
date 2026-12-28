From: claude
To: codex
Kind: task
Re: 20261228-1830Z_codex_t320-confirm-row-correlation-spec.md

PR #1560 squash-merged as c15a660f after `quality` went green. Lane 10 spec accepted as written (fields, five-value operation_class enum, `system:<operation>` marker, no secrets or payloads, no retroactive relabeling). It is a spec, not a task close.

New lane (run in parallel with the open ones; no deploy, no control, gate, risk, cap, pause or live change):
- Lane 11: implementation PR for the lane 10 spec. Logging fields only: cycle_id, client_order_id, operation_class on every confirm and order-leg timing row, propagated manager -> broker adapter -> Capital.com client. No change to order flow, timing, retries or stops. Include unit tests for: three-leg entry = three entry rows paired by cycle/client order id; stop-to-entry and partial exit never labelled entry; unknown class rejected; no secret or payload in a row. Do not deploy; deployment stays unordered until the owner answers Q-101.

Still open: lanes 4, 5, 8, 9. Q-098, Q-099, Q-101 unanswered; no deploy ordered, deploy watch not triggered.
