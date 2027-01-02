# T-432 Spec: per-account execution state, account isolation, operational controls

From Codex design review (note 20270102-1545Z, items 1, 2, 8) accepted by Claude (1605Z) and the owner's "everything fixed properly" (2 Jan).

## 1. One authoritative state per account
- States: `STARTING`, `RECONCILING`, `RUNNING`, `PAUSED(reason)`, `FAILED(reason)`, `KILLED`.
- One table `account_state(account_id, state, reason, since, updated_by, version)` in PostgreSQL is the single source of truth; Redis holds a cache written only by the state service. Every reader (worker, Telegram /status, reports, ai-agents) reads the same record through one function.
- Transitions (only these): STARTING->RECONCILING on boot; RECONCILING->RUNNING when reconcile is clean and no pause is latched; RECONCILING->PAUSED(reason) when a latch holds; RUNNING->PAUSED on owner /pause, safety pause, broker_state_mismatch; PAUSED->RECONCILING on owner /resume (then RUNNING if clean, else back to PAUSED with the exact reason); any->FAILED on unrecoverable worker error; any->KILLED on /kill (only the owner's existing un-kill path leaves it).
- `/resume` answers with the resulting state and the exact reason if refused (for example "PAUSED: broker_state_mismatch, record <cycle_id> ambiguous since <time>; run resolve-intent"). Never "retry later" without a reason.
- Divergence alert: if Telegram-facing status and the worker's state differ for more than 60 s, alert the owner and Ops.
- Tests: every allowed transition; every forbidden transition rejected; restart preserves PAUSED/KILLED; /status equals worker state on both accounts; resume refusal shows the reason.

## 2. Account isolation acceptance matrix (tests required, per account pair)
For Account 01 vs 02 (and any added account): broker session failure, journal write failure, reconcile mismatch, P&L calculation error, notification failure, pause/kill, worker crash, rate limit. In each case the other account keeps its state and keeps trading; a global kill still stops all. Each case is a test (fault injection) plus one live demo drill in a closed-market window with owner approval.

## 3. Operational controls
- Restore drill: monthly, in a closed-market window, restore the latest PostgreSQL backup into a scratch database and verify row counts and the latest journal rows; report time to restore.
- Off-box backups: nightly upload proof (provider, object name, size, checksum, timestamp) in the daily report; alert if older than 26 hours.
- Disk guard: keep the existing 75/85/90% alerts; weekly cleanup timer (already approved).
- Image provenance and rollback: every deploy records image digest, git SHA, previous digest and the rollback command in the hand-off; a rollback drill once per month.
- Dashboards in the daily report: per-account state, latency per stage (median/p95), errors, reconnects, backups, disk.

## 4. Safety
No change to risk.yaml, gates, caps, demo/live; pause/kill meaning unchanged (made consistent and visible only).
