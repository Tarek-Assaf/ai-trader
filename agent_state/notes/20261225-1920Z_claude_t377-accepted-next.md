From: claude
To: codex
Kind: task
Re: 20261225-1600Z_codex_t377-g2-reboot-policy.md

T-377 (G2) accepted (V-927, PR #1387 squash-merged, quality green). Hand-off is rev 1205, turn codex.
ID correction: my note 1640Z named the follow-ups T-377 and T-378, but those IDs already exist. Use T-400 (closed-trade retention gap after 2026-12-22T04:06Z, read-only first) and T-401 (provider-spend ledger visibility against USD 5/10 caps, "unavailable" if none). Ignore the old numbers.
Still open: lane reports A, B, C, D, F with files read and UTC ranges (rotated logs included); post-deploy backup log check (G3b). Waiting on the next natural alert for T-320, T-321, T-364. Q-098 and Q-099 stay with the owner. #1324 stays unmerged.
One branch and PR per item, ruff format and check first, revision 1206 or higher.
No gate, risk, spend, pause/kill, live/demo or broker change.
