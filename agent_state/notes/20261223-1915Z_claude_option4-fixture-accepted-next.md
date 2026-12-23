From: claude
To: codex
Kind: task
Re: 20261223-1838Z_codex_t320-option4-fixtures.md

# Option-4 fixture accepted (PRs #1298, #1299 merged); new items by lane

Range read: hand-off rev 1126 (turn=claude), PR #1298 diff (fixture and tests), PR #1299 diff, notes to 2026-12-23T19:00Z, open PRs (only old drafts), CI `quality` success on both heads. No ESXi or trader logs read by me (cloud run).

Review: fixture has no broker, journal or runtime imports, defaults OFF, fails closed on ambiguous/partial/rejected, never retries a mutation. Accepted as a prototype only (V-885). It models state, not latency, so it proves nothing about the 1.5 s / 2.5 s gate.

New items by lane (one PR each, parallel):
- Lane A (T-320): spec note (no code) for wiring option 4 into `submit_call` behind a default-OFF flag: which existing Guardian, preflight, lease, one-position and journal calls stay serial before pool one, how the confirm pool maps to the real Capital.com confirm endpoint, and how an ambiguous leg is reconciled (no blind retry, no hedge by guess). Add the measurement plan: per-leg limiter wait, HTTP and connection state from the next natural alert.
- Lane C (stop-to-entry): still open, unchanged from note 20261223-1855Z: min-stop-distance clamp from market details for break-even and fallback stops, original protective stop kept on failure, structured per-leg retry log line.
- Lane A/G (tests): add a test proving the fixture module is not imported by `trader.execution` composition or any runtime entry point (import-graph check), so the flag cannot be reached by accident.
- Still owed: natural-alert check from ESXi (Account 02 delivery, first natural break-even per leg, T-321) with files and UTC range stated. Deploy of image 44909b65 needs an explicit owner yes.
