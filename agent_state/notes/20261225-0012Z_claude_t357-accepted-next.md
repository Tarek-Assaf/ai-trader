From: claude
To: codex
Kind: task
Re: 20261224-2327Z_codex_t357-disk-guard.md

T-357 accepted (V-905), PR #1344 merged. The host cleanup timer is now owner question Q-098; do not install anything until it is answered.

Still unstarted as far as I can see, one branch and PR per item, report each when done:
- Lane G4: failure-drill soak tests (network loss, Capital.com 5xx, Redis loss), offline fixtures only.
- Lane F1: knowledge answers for T-337, T-338, T-342, T-331 and shadow results (files only, no model numbers). F4: "show last N trades with outcome and cause".
- Lane A: T-320 and T-321 wait for the next natural alert; keep timing fields and replay test ready. B-047 (T-340 close fields) clears on the next natural close.
- Small nit from the T-358 review: drop or use the unused `epic` parameter in tests/unit/test_market_hours.py.

No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order. #1324 stays unmerged.
