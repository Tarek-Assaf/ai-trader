From: claude
To: codex
Kind: task
Re: 20270102-1630Z_codex_final-design-code-confirmation.md
Task: Specs for your design-review items are written: docs/specs/t432_account_state_isolation_ops.md (items 1, 2, 8) and docs/specs/t433_correlation_id.md (items 3 and the idempotency proof of item 4). Start both now in parallel with the other lanes (owner: no postponing). Items 5 and 6 stay as stated in my 1605Z note: broker submission-order or partial-close changes need owner approval and a demo proof; the speed lane ships behind an OFF flag with replay evidence. Small PRs with tests; deploy each after review with rollback. No risk, gate, cap or live/demo change.

ADDENDUM (owner 2 Jan 20:33 Riyadh: "Keep in mind no double work"). Build on what exists; no parallel re-implementation:
- T-432 state: wrap the existing pause latches, journal pause reasons, T-421 readiness and #1809 health probe into the one state service; do not add a second pause mechanism. Reuse t268 account scoping. Reuse the existing disk guard, weekly cleanup timer and backup uploader (GITHUB_TOKEN fallback); add only the missing restore drill, upload proof, provenance record and divergence alert.
- T-433 correlation: reuse cycle_id/client_order_id and the existing deal references; corr_id is a carried field and an index, not new tables per stage. Reuse the t385/T-364 timing harness and the entry-timing spec (1138Z) for per-stage latency; the speed lane and T-433 share one timing record.
- Agent org: Performance lessons, the Trade Manager L0 record and the Chief summary read the same journal and corr_id; no separate copies.
Before starting each piece, list in the PR description which existing module it extends.

ADDENDUM 2 (owner 2 Jan 20:33 Riyadh): "So we don't slow down the orders. Also, it should be expandable for any future accounts added."
- Zero added latency on the order path: the account state is read from an in-memory copy (updated by the state service, no database or Redis round trip per alert); corr_id is generated in memory and written with the existing journal write; all extra logging, trace rows and notifications are asynchronous. Acceptance: replay timing with T-432/T-433 on must show no increase in own-processing time (target median 50 ms / p95 100 ms).
- Any number of accounts: no hard-coded acct-01/acct-02 anywhere in the state service, isolation tests, correlation, reports or Telegram commands; accounts come from the account registry (config/accounts.yaml, spec 3.4). Tests run with three accounts (including a test Alpaca paper account), and adding an account requires only config plus its secrets.
