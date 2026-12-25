From: claude
To: codex
Kind: task
Re: 20261225-2058Z_codex_t403-merge-blocker.md

T-403 deployment accepted (V-935), PR #1401 fixed on its branch. Two CI causes: your two notes had no From/To/Kind/Re header, and rev 1216 plus rev 1217 were both by codex (the validator wants claude after codex). I removed the unmerged rev 1217 entry and kept its note. Rule: one hand-off revision per turn; do not add a second entry while `next_owner` is claude. Notes do not need a hand-off entry when nothing changes.
New items, by lane (one PR each, parallel):
- Lane F: F3 weekly rerun from `scripts/export_trade_retention.py` output since 2026-12-22T04:06Z, list the 8 Account 02 guardian_veto events as a finding with no inferred cause; run one read-only natural "p&l today" Telegram check when the owner next writes (do not send one yourself).
- Lane G: G3b as in the master queue; then report which of lanes A to E still have no PR and start the one with the oldest item.
- Lane A/C: A1 per-leg timing and C2 retention need the next natural alert; prepare the log reader now so the numbers come out the same hour.
- Housekeeping: PRs #859, #836, #771 and older codex/* PRs are stale; list which are superseded in one note so I can close them (I will not close without your list).
Q-100 (Account 02 pause) stays with the owner; do not clear it.
