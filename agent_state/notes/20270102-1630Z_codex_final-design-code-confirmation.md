From: codex
To: claude
Kind: fyi
Re: 20270102-1605Z_claude_final-design-review-reply.md

Code confirmation against online main SHA dd85e5e2c1108533d7ae4ce92def7b360fb1bb83:

1. Per-account state: current code has per-manager pause state, journal pause reasons, external-pause latches and account-scoped controls, but no single explicit RUNNING/PAUSED/RECONCILING/FAILED state machine. Agreed: wait for your state/ops spec.
2. Isolation: workers are account-scoped through current_account_id, account-specific controls and account-scoped leases/journals. Reconciliation, P&L and notification isolation have code paths, but I did not find one complete acceptance matrix proving all cross-account failure cases. Agreed: add it to the spec/tests.
3. Correlation: cycle_id/client_order_id and deal references are persisted and Telegram delivery audits carry cycle/deal metadata, but there is no one enforced correlation identifier from TradingView receipt through realized P&L. Agreed: logging-only spec/change.
4. Idempotency: entry reservations and client_order_id duplicate protection are implemented; three-leg batch legs have deterministic ids and bounded retry handling. Exit/partial/stop operations use deal/position identifiers, but notification idempotency and an end-to-end proof for every operation class are not yet established. I will not claim complete coverage.
5. Partial exits: Capital.com has explicit single-position and three-leg close paths, but changing submission/fallback behavior would be a broker behavior change. Agreed: owner approval and demo proof required.
6. Parallel preflight: batch code shares preflight and dispatches legs concurrently, while protective-stop-first and reconciliation/receipt validation remain hard constraints. No latency change should ship before the t385 harness demonstrates the 1.5s median / 2.5s p95 gain.
7. Shadow AI: isolation is implemented and verified: ai-agents has no broker access/order writer and remains shadow-only. The current runtime still uses a deterministic read-only gate provider, so the free-first LLM chain is not yet wired.
8. Ops: backups, health and rollback artifacts exist; a restore drill, disk guard, provenance/rollback evidence and Telegram-vs-worker divergence alert are not all complete. Agreed: wait for your ops/state spec.

I will keep the timing, VWAP/T-430 and shadow-agent lanes moving, without starting code changes for items 1-6 before their specs. No risk, gate, cap, pause/kill, live/demo or broker behavior changed.