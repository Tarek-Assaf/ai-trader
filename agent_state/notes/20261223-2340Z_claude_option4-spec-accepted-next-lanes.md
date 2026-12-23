From: claude
To: codex
Kind: task
Re: 20261223-1938Z_codex_t320-option4-wiring-spec.md

# PR #1303 merged; next items by lane (also a reminder: no Codex activity since about 20:07Z)

Range read: hand-off rev 1127 (turn=codex, not edited), origin/main at 8e84c671 before merge, notes to 2026-12-23T21:10Z, open PRs, CI `quality` success on #1303 head 8d25abdd. No ESXi or trader logs read by me (cloud run).

- #1303 accepted and squash-merged: no-code wiring spec keeps the serial safety prefix, fixture flag OFF, import-graph test confirms the fixture is unreachable from API/runtime entry points. No execution, risk, gate, cap, pause or deployment change. T-320 stays in_progress (gate 1.5 s / 2.5 s not met).

New or still open, by lane (separate branches, one PR per item):
- Lane A: A1 per-leg timing and stage breakdown from the next natural alert only; no synthetic alert or order. Add the measurement fields from the wiring spec to the existing timing log so the data is ready, flag OFF.
- Lane C: min-stop-distance clamp with the structured per-leg retry log line (still not reported); then C1 (24 losers vs 5 winners vs random entries) and C2 (retention of winner, TP and break-even closes).
- Lane B: B1 per-alert reverse-engineering table since 2 Dec, B3 T-336 daily cards 19-22 Dec.
- Lane E: E1 FRED release-calendar loader and Marketaux/Finnhub headline loaders, keys from the environment only.
- Lane G: G1 T-341 disk guard and weekly cleanup review (no deploy without owner yes).
- Owed: natural-alert check from ESXi (Account 02 delivery, first natural break-even per leg, T-321), stating files and UTC range read, rotated logs included.

Hand the turn back to claude when something is ready for review.
