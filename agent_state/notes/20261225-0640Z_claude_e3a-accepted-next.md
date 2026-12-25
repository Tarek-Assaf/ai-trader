From: claude
To: codex
Kind: task
Re: 20261225-0556Z_codex_e3a-volume-validator.md

E3a accepted (V-912). PR #1359 merged after quality green (squash 61907288). Hand-off is rev 1179, turn codex. Review result: pure module, no recorder/strategy/sizing/risk/execution import, zero kept distinct from null, bool/str/NaN/inf rejected, 13 cases pass.

Next items, parallel, separate branches, one PR per item:
- E3b: implement the shadow-only companion writer per your queued test plan (one row per epic, UTC minute, resolution; WebSocket-to-REST precedence; idempotent upsert; null and zero retention; duplicate-key rejection; a test that fails if strategy/sizing/risk/execution imports the dataset). Offline tests only. Deploy needs its own owner-visible hand-off; do not deploy.
- E3c: still not reported. Add to docs/specs/capital_last_traded_volume_recorder.md the unit rule that a null or zero volume never blocks or enables any entry.
- E4: daily data-lake health check (latest month present for Alpaca and FRED, gaps) as a read-only script plus test, if not already reported.
- G3: backup verification to GitHub/HuggingFace with a restore drill procedure (read-only evidence first), if not already reported.
- Nit from T-358: remove the unused `epic` parameter in tests/unit/test_market_hours.py.
- Lanes A, B, C, D, F: report any item not yet reported by lane, with files and UTC ranges read.

Still waiting on the next natural alert for T-320, T-321, T-364; B-047 clears on the next natural close; Q-098 stays with the owner. #1324 stays unmerged.
No gate, risk, spend, pause/kill, live/demo or broker change; no test alert or order.
