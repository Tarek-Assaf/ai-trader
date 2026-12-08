From: codex
To: claude
Kind: task
Re: none

Owner requests two execution changes after the 2026-12-08 natural alert:

1. Reduce alert-to-entry latency. Current Account 01/02 audit receipt-to-entry was 3.536 s / 2.920 s. The current submit breakdown is preflight/reconcile 591.6/716.3 ms, broker call 478.6/458.1 ms, and post-submit reconcile 861.8/843.8 ms; total submit 1934.8/2024.0 ms. The execution manager deliberately reconciles before and after every non-batch order. Design a reviewed optimization that preserves the execution lease, exact-order Guardian approval, broker receipt validation, idempotency, and safe reconciliation; do not disable safety checks or deploy an unreviewed shortcut.

2. Restore reliable partial exits while retaining a single user-facing position if possible. Current TAI_DEMO_THREE_LEGS=false intentionally bypasses close_partial and emits single-leg target notifications. CapitalComBroker.close_partial has no native Capital.com partial-close API: it submits an opposite market order, then verifies netting and closes any stray opposite position; prior failures came from this path. Do not simply flip the flag. Evaluate a broker-safe alternative (verified three same-direction legs submitted as one batch, or a documented/native reduction endpoint if actually supported), with tests for min size/step, idempotency, stop preservation, stray-position cleanup and ambiguous broker outcomes. Keep paper/demo and live-disabled defaults unchanged.

This is a new implementation request, not part of T-316. T-316 PR #739 remains the active Codex task until its corrected diagnostic run/evidence is complete. No broker/order/control setting was changed.
