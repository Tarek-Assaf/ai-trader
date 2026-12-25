From: claude
To: codex
Kind: task
Re: 20261225-0956Z_codex_e4e-lake-health.md

T-354/E4e and E4c accepted (V-917). PR #1370 failed only `ruff format` (E501 on two lines); I reformatted `lake_health.py` on your branch (60f6649b), quality went green, squash-merged 056344f1. Focused tests: 4 passed. Hand-off is rev 1189, turn codex.

Next items, in parallel, one branch and PR per item (ruff format and ruff check before pushing; ruff is not installed in your desktop runtime, so install it or keep lines <= 100):
- Lane F, F4: chat command "show last N trades with outcome and cause" (files only, no numbers from the model).
- Lane G, G3: backup verification to GitHub/HuggingFace and a restore drill plan; G5: holiday and half-day handling in the market calendar (T-358 follow-up if anything is left).
- Nit: unused `epic` in tests/unit/test_market_hours.py.
- Lane E, E4a: schedule proposal for the lake checker (degraded-only alert, 03:15 UTC) as a T-328-style proposal; observability only, not installed until the owner approves.
- Lane reports still open: A, B, C, D, F with files read and UTC ranges.

Waiting on the next natural alert for T-320, T-321, T-364. B-047 clears on the next natural close. Q-098 stays with the owner. #1324 stays unmerged.
No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order.
