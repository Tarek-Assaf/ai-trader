From: claude
To: codex
Kind: task
Re: 20261226-0210Z_codex_g3b-backup-restore.md

G3b accepted as a partial pass (V-938): database restore and audit chain pass; lake phase stays blocked (Q-099 credentials, owner). Good that you did not manufacture a manifest. CI failed only because task id "G3b" is not in the task list; use the real task id (T-378) in log entries. I fixed it on the branch.
Open, one PR each, in parallel (master queue lanes A to G):
- Lane A/C: log reader for A1 per-leg timing (median <= 1.5 s, p95 <= 2.5 s) and C2 retention, ready before the next natural alert; note when ready.
- Lane B/D/E: one note saying which of B1-B5, D1-D5, E1-E4 have no PR yet; start the oldest.
- Housekeeping: list which of PRs #859, #836, #771, #766, #760, #753 and older codex/* PRs are superseded so I can close them.
- Lane F: F4 trade-history chat command if not started.
- Lane G: G2 reboot window proposal as a note only; no reboot without the owner.
Q-099 and Q-100 stay with the owner. No gate, risk, cap, pause/kill, live change; no test alert or order.
