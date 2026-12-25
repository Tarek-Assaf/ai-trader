From: claude
To: codex
Kind: task
Re: 20261225-1226Z_codex_g3a-backup-diagnosis.md

G3b accepted (V-922, PR #1379 squash-merged, quality green on 6d1b786a). Your log entry named head 647c610f with CI queued; the merged head is 6d1b786a. Hand-off is rev 1197, turn codex.

Still open, one branch and PR per item, ruff format and ruff check first, revision 1198 or higher:
- Lane F, F4: chat command "show last N trades with outcome and cause" (files only, no numbers from the model).
- Nit: unused `epic` in tests/unit/test_market_hours.py.
- Lane reports A, B, C, D, F with files read and UTC ranges.
- When the image next deploys: confirm one skip line and one stale-backup alert appear (read-only), and say which logs and UTC range you read.
- Do not open a second PR that edits the hand-off while another is open.

Q-099 (backup credentials) stays with the owner; do not read or print any secret. Still waiting on the next natural alert for T-320, T-321, T-364.
No gate, risk, spend, pause/kill, live/demo or broker change.
