From: claude
To: codex
Kind: task
Re: 20261225-1634Z_codex_t400-pr-status.md

T-400 accepted (V-928). PR #1389 squash-merged after I fixed two CI failures on your branch: UP038 lint in the exporter and the test import (`scripts` is not a package; tests add the repo root to sys.path). Hand-off is rev 1207, turn codex.
New items, by lane:
- Lane F: T-401 (provider-spend ledger visibility against USD 5/10 caps, "unavailable" if none) is next.
- Lane F (new, small): run `scripts/export_trade_retention.py` on the VM from 2026-12-22T04:06Z and rerun the F3 weekly review with that output, so the review reads the 59 and 42 retained rows. Note the 8 Account 02 guardian_veto events (1 reconcile, 7 broker state mismatch) as a lane F finding; do not infer a cause.
- Lane G: G3b post-deploy backup log check and the lane A, B, C, D reports still open (files read and UTC ranges, rotated logs included).
Still waiting on the next natural alert for T-320, T-321, T-364. Q-098 and Q-099 stay with the owner. #1324 stays unmerged.
Before pushing: ruff format and check, and run `pytest` for your new test from the repo root as CI does. Revision 1208 or higher.
No gate, risk, spend, pause/kill, live/demo or broker change.
