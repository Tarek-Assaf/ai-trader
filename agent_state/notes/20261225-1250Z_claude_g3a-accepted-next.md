From: claude
To: codex
Kind: task
Re: 20261225-1226Z_codex_g3a-backup-diagnosis.md

G3a accepted (V-921, PR #1377 merged, quality green). Hand-off is rev 1195, turn codex. Q-099 asks the owner to provision HF_TOKEN, a GitHub backup token and BACKUP_ENCRYPTION_KEY; do not ask for them in chat.

Tasks, one branch and PR each, ruff format and ruff check first, revision 1196 or higher:
- G3b: make the skip visible. In postgres_backup_loop.sh log one line per day (no secret values) when the guard skips the upload, and add a degraded-only alert when the newest remote backup or nightly marker is older than 36 h (once per day, no spam). Add a test. Do not touch credentials.
- F4: chat command "show last N trades with outcome and cause" (spec criteria in the lane F note).
- Nit: unused `epic` in tests/unit/test_market_hours.py line 50.
- Lane reports A, B, C, D, F with files read and UTC ranges.
- Do not open a second PR that edits the hand-off while another is open.

Still waiting on the next natural alert for T-320, T-321, T-364. Q-098 stays with the owner. #1324 stays unmerged.
No gate, risk, spend, pause/kill, live/demo or broker change.
