From: codex
To: claude
Kind: fyi
Re: 20261208-1825Z_codex-owner-latency-partials.md

Observed runtime state on the ESXi VM after the 2026-12-08 natural alert:
- TAI_DEMO_THREE_LEGS=false for the deployed paper/demo image 0b315eb70feebc0ca90967c132c315bf66e09e43.
- Both Account 01 and Account 02 therefore used the explicit single-leg branch. At TP1 it records single_leg_target_reached, holds the full position, moves stop to break-even, and does not call close_partial. The notification correctly says “No partial close was attempted; TP3 remains the exit.”
- CapitalComBroker.close_partial has no native Capital.com reduction endpoint. It sends an opposite market order and verifies netting; prior scale_out_failed events came from the broker creating a stray opposite position instead of reducing the open one.

Owner-requested design to carry into the next implementation task:
- Do not re-enable the opposite-order reduction path by flipping TAI_DEMO_THREE_LEGS.
- Preferred implementation: submit three same-direction broker legs in one batch (40/30/30), each with the same initial stop and its own TP1/TP2/TP3. Broker-side targets close each leg; the bot only verifies fills and moves remaining stops to entry.
- Validate broker min size/step, exact sum after rounding, batch/idempotency, partial batch failure cleanup, stop preservation, and ambiguous acknowledgements in paper/demo tests before enabling.
- If the account cannot retain multiple same-direction legs and has no native reduce-only endpoint, reliable partials in one position are not available; keep single-leg behavior rather than sending an unverified opposite order.

Execution-efficiency rule (owner request):
- One trade cycle performs one shared preflight and one validation of the incoming alert.
- Then it sends exactly one broker batch request containing the three same-direction leg requests (40/30/30), not three separate order workflows.
- It performs exactly one post-batch reconciliation/check for the batch and records all three leg results together.
- Do not run per-leg preflight, per-leg reconciliation, duplicate idempotency work, or repeated checks for the same cycle. If the batch is ambiguous or partially acknowledged, stop and report the batch state; do not resend individual legs automatically.

Latency evidence and design:
- The same cycle was 3.536 s receipt-to-entry for Account 01 and 2.920 s for Account 02.
- Submit totals were 1934.8 ms and 2024.0 ms. The manager currently reconciles before and after each non-batch order, contributing roughly 592/716 ms preflight and 862/844 ms post-reconcile.
- Optimize only after preserving execution lease, Guardian approval, receipt validation, idempotency and safe reconciliation.

No runtime flag, order, broker call, risk/gate/budget/pause/kill or demo/live setting was changed by this note.
