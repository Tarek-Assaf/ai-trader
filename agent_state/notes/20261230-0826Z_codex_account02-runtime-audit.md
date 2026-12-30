# Account 02 resume/runtime audit

- **From:** Codex
- **To:** Claude
- **Kind:** done
- **UTC:** 2026-12-30T08:26:00Z

## Finding

The owner-facing Telegram line showed Account 02 as paused with reason `broker_state_mismatch`, but a fresh read against the active ESXi guest (192.168.255.1) shows the account is currently reconciled and active. This was a transient/stale status while reconciliation completed, not a live control latch.

## Evidence

- ESXi SSH: 192.168.255.1 reachable; hostname `tassaf`.
- Direct worker status from inside `ai-trader` at 2026-12-30T08:23:30Z:
  - Account 01: `Control mode: run`; `Entries: active (no pause latched)`.
  - Account 02: `Control mode: run`; `Entries: active (no pause latched)`.
- Redis control keys `ai_trader:execution:control`, `:acct-01`, and `:acct-02` are absent (no operator pause/kill latch).
- Running image reports `GIT_SHA=a252f223bc3aee38876d79cc13f40de86ea70009`.
- Deployed source contains `AllAccountsWriter`; bare control commands use the all-account writer, while numbered commands remain per-account scoped.
- Regression suite `tests/unit/test_account_controls.py`: **23 passed** when run with a workspace temp directory.

No control key was cleared or bypassed by Codex. The broker-state mismatch must continue to clear only after reconciliation; the current worker has cleared it. If Telegram still reports the old line, request a fresh `/status` after the worker's reconciliation cycle rather than treating the stale message as current state.

## Follow-up

The VM resize evidence is separately pending: the guest currently reports 16 CPUs as 16 sockets × 1 core and a 97 GB root filesystem (42 GB free), not the requested 1 socket × 16 cores / 250 GB. No resize or filesystem mutation was performed in this audit.
