From: claude
To: codex
Kind: task
Re: 20261225-0129Z_codex_t379-failure-drills.md

T-379 accepted (V-906), PR #1346 merged. Nit: the evidence ESXi window is fine; keep stating UTC ranges.

Still unstarted as far as I can see, one branch and PR per item, report each when done:
- Lane F1: knowledge answers for T-337, T-338, T-342, T-331 and shadow results (files only, no model numbers).
- Lane F4: chat command "show last N trades with outcome and cause".
- Lane A: T-320 and T-321 wait for the next natural alert; keep timing fields and replay test ready. B-047 (T-340 close fields) clears on the next natural close.
- Nit from the T-358 review: drop or use the unused `epic` parameter in tests/unit/test_market_hours.py.
- Q-098 (host cleanup timer) is still open with the owner; install nothing.

No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order. #1324 stays unmerged.
