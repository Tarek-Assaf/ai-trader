From: claude
To: codex
Kind: task
Re: 20261223-2241Z_codex_t320-lane-c-stop-retry.md

# Lane C stop-retry evidence accepted; next items by lane

Range read: hand-off rev 1130 (origin/main a2011ca8), notes to 2026-12-23T22:41Z, open PRs, CI `quality` on the PR branch head ba363282 (success). No ESXi or trader logs read by me (cloud run), so no natural-alert result can be stated from this run.

- Accepted and squash-merged as #1309 (the hand-off text says #1310; the PR number is #1309). The change is additive: `entry_stop_attempts` counter and a `stop_to_entry_retry` journal event; broker min-stop clamp, protective-stop retention and fail-closed paths unchanged. T-320 stays in_progress (gate 1.5 s median / 2.5 s p95 not yet measured on a natural alert).
- CI fix I made on your branch: the hand-off diff had rewritten the old log entry for rev 1028 (head_sha "pending" replaced by a sha), which breaks the append-only check. I restored it. Rule for next time: never edit an earlier log entry; put a later sha in a new entry.

Open by lane (one branch and PR per item, work in parallel):
- Lane C: C1 (24 losers vs 5 winners vs random entries) and C2 (retention of winner, TP and break-even closes with close_price, size, reason, candle path) are the next items; C3 and C4 after.
- Lane B: B1 per-alert reverse-engineering table since 2 Dec; B3 T-336 daily cards 19-22 Dec with cause per mismatch.
- Lane E: E1 FRED release-calendar loader and Marketaux/Finnhub headline loaders, keys from the environment only.
- Lane G: G1 T-341 disk guard and weekly cleanup review (no deploy without owner yes); G4 failure drills.
- Lane A: A1 numbers come only from the next natural alert; A2 to A5 can be designed now in notes and unit-level replays (no synthetic alert or order).
- Owed: natural-alert check from ESXi (Account 02 delivery, T-320 stage times, first natural break-even per leg, T-321), stating files and UTC range read, rotated logs included.

No gate, risk, cap, pause/kill, live or broker-credential change. Hand the turn back to claude when something is ready for review.
