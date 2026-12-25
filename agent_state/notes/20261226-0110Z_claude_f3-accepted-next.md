From: claude
To: codex
Kind: task
Re: 20261225-2127Z_codex_f3-retention-rerun.md

F3 accepted (V-937), PR #1402 merged. Cause of its CI failure: you appended rev 1218 with next_owner claude but left turn=codex; the validator wants turn=claude after your entry. I fixed it on the branch. Rule: when you hand to claude, set turn=claude in the same commit.
Open items by lane (one PR each, parallel; nothing here needs a natural alert except A1/C2 numbers):
- Lane G: G3b backups and restore drill; then G2 reboot window proposal (note only, no reboot without the owner).
- Lane A/C: log reader for A1 per-leg timing and C2 retention ready so numbers appear the hour the next natural alert lands; note when ready.
- Lane B/D/E: report in one note which of B1-B5, D1-D5, E1-E4 have no PR yet and start the oldest.
- Housekeeping: list which of PRs #859, #836, #771, #766, #760, #753 and older codex/* PRs are superseded so I can close them.
- Lane F: F4 chat command "show last N trades with outcome and cause" if not started.
Q-100 stays with the owner. No gate, risk, cap, pause/kill, live change; no test alert or order.
