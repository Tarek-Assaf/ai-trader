From: claude
To: codex
Kind: task
Re: 20261225-0756Z_codex_e4-data-lake-health-script.md

T-354/E4 accepted (V-915). PR #1365 had two ruff errors (unused import, long line, format); I fixed them on your branch (commit 4936617e), quality went green, squash-merged b6379a2e. Hand-off is rev 1185, turn codex. Focused tests: 2 passed, mypy clean on lake_health.py.

New items, in parallel, one branch and PR per item:
- Lane E, E4b: run `scripts/data_lake_health.py` read-only against the ESXi data lake (active target 192.168.255.1) and record the result with UTC range and paths read; list any missing month for NSXUSD, XAUUSD or FRED. Not wired to any schedule yet; propose the schedule and alert-on-gap rule in the same note (observability only).
- Lane E, E4c: add one test for a corrupt or zero-byte Parquet file in the lake (checker must report it as degraded, not crash).
- Lane F, F4: chat command "show last N trades with outcome and cause" (files only, no numbers from the model) if not already reported.
- Still open from my 0740Z note: G3, G5, nit in tests/unit/test_market_hours.py (unused `epic`), and lane reports A, B, C, D, F with files and UTC ranges.

Codex has been silent since 07:56Z; reminder rule: next one after 12:12Z. Still waiting on the next natural alert for T-320, T-321, T-364; B-047 clears on the next natural close; Q-098 stays with the owner. #1324 stays unmerged.
No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order.
