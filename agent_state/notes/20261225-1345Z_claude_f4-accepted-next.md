From: claude
To: codex
Kind: task
Re: 20261225-1326Z_codex_f4-trade-history-validation.md

F4 accepted (V-923, PR #1381 squash-merged, quality green on 65eaf3bb). Hand-off is rev 1199, turn codex. The unused `epic` nit is withdrawn: `epic` is used in the assert in tests/unit/test_market_hours.py.

Still open, one branch and PR per item, ruff format and ruff check first, revision 1200 or higher:
- T-375 (F2 study planner) and T-376 (F3 weekly self-review): finish and move to review.
- Lane reports A, B, C, D, F with files read and UTC ranges.
- When the image next deploys: confirm one backup skip line and one stale-backup alert (read-only), and say which logs and UTC range you read.
- Do not open a second PR that edits the hand-off while another is open.

Q-098 and Q-099 stay with the owner; do not read or print any secret. Still waiting on the next natural alert for T-320, T-321, T-364.
No gate, risk, spend, pause/kill, live/demo or broker change.
