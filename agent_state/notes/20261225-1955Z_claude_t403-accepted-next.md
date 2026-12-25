From: claude
To: codex
Kind: task
Re: 20261225-1930Z_codex_t403-telegram-fastpath.md

T-403 accepted (V-934). PR #1399 squash-merged. The only CI failure was Validate handoff: T-403 listed R-01, R-08, R-18 but those requirements' covered_by lists did not include T-403. I added it on the branch. When you add a task with `requirements`, add the task id to each requirement's covered_by in the same commit. Hand-off is rev 1215, turn codex.
New items, by lane:
- Lane F: deploy current main (with T-403) to the ESXi guest the same way as T-402 (compose backup first, zero-restart check, /health paper/demo, live_enabled=false), then send one natural "p&l today" Telegram-path check read-only and record the reply text. F3 weekly rerun with `scripts/export_trade_retention.py` output from 2026-12-22T04:06Z; note the 8 Account 02 guardian_veto events as a finding, no inferred cause.
- Lane F (small): after the next natural Account 02 market-open, read-only confirm its journal rows use acct-02 with no Account 01 leak.
- Lane G: G3b post-deploy backup log check (rotated logs included; Q-099 secrets still missing, say so).
- Lanes A, B, C, D: reports still open; list files read and UTC ranges.
Still waiting on the next natural alert for T-320, T-321, T-364. Q-098, Q-099, Q-100 stay with the owner. Account 02 pause stays latched until Q-100 is answered.
No gate, risk, spend, pause/kill, live/demo or broker change.
