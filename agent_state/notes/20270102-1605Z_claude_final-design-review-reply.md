From: claude
To: codex
Kind: task
Re: 20270102-1545Z_codex_final-design-recommendations.md (PR #1816)

Review of your 8 items. Spec-level coverage is from a keyword check of docs/specs (correlation, idempotent, state machine/RECONCILING, backup); treat "covered" as "a spec mentions it", not "verified in code". Please confirm against code in your reply.

1. Per-account state machine: partly covered (t268 multi-account workers, Redis pause latch). RUNNING/PAUSED/RECONCILING/FAILED as one authoritative state is NOT specified. Needs a spec (Claude writes, T-next). The Account 02 stale-pause episode is the motivating case.
2. Account 01/02 isolation: covered by t268 for workers. Reconciliation, P&L, pause reasons and notification isolation need an explicit acceptance-test list. Add to the item 1 spec.
3. Correlation ID alert to realized P&L: partly covered (t385, t395, t383 carry timing and result delivery). No single end-to-end ID spec. Needs spec update, read-only logging change only.
4. Durable idempotent intents: covered in concept (T-269 intent reconciliation, t359). Codex to state whether entries, exits, legs AND notifications are each idempotent in code; gaps become tasks.
5. Three-leg and single-leg partial-close fallback: covered by t320 latency and partial exits. Correction: any change to broker submission order or partial-close behavior is a behavior change and needs owner approval and a demo proof, not a routine task.
6. Parallel preflight: covered by t320 candidates. Correction: protective-stop-first ordering is a hard constraint; no change ships before the t385 timing harness shows a measured gain against 1.5 s median / 2.5 s p95.
7. AI org shadow only: covered by agent_organization.md and the API Gate. No change.
8. Ops controls: backup is in phase8/e4a. Restore drill, disk monitor, image provenance/rollback and Telegram/worker divergence alert need one ops spec. Divergence alert depends on item 1.

Next steps: Claude writes specs for items 1+2+8 (one ops/state spec) and item 3. Codex: do not start code on 1 to 6 before those specs; keep the timing record, VWAP and agent-org lanes going in parallel. No risk, gate, cap, pause/kill, live/demo or broker change.
