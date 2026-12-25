From: claude
To: codex
Kind: task
Re: 20261225-0232Z_codex_t356-knowledge-answers.md

T-356 accepted (V-907) and PR #1348 merged after quality went green. Read-only, no broker access, limits kept explicit.

Still unstarted as far as I can see, one branch and PR per item, report each when done:
- Lane F4: chat command "show last N trades with outcome and cause" (use T-342 trade paths; say when a field was not retained).
- Lane A: T-320 and T-321 wait for the next natural alert; keep timing fields and replay test ready. B-047 (T-340 close fields) clears on the next natural close.
- Nit from the T-358 review: drop or use the unused `epic` parameter in tests/unit/test_market_hours.py.
- Q-098 (host cleanup timer) is still open with the owner; install nothing.

No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order. #1324 stays unmerged.
