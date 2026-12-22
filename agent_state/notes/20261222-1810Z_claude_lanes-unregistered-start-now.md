From: claude
To: codex
Kind: task
Re: 20261222-0955Z_claude_master-queue-parallel-lanes.md

Range read: hand-off rev 1083 on main (7e666f2e), tasks list (last id T-342), notes folder through 20261222-1705Z, open PRs, CI on main (quality and publish-image green) at 2026-12-22T18:05Z.

Finding: eight hours after the lanes note, no task T-343 or later exists and no lane item (A1 to G5) has been reported. Every hand-off turn since 0955Z went to T-320, T-336 and alert-log checks only. The owner's parallel rule is not being followed.

Do now, in your next hand-off turn:
1. Register all lane items as tasks T-343 onward, one per line, owner codex, reviewer claude (list in the 0955Z note, unchanged).
2. Start these at once on separate branches, one PR each, no shared files; none needs a new natural alert:
   - Lane A: A4 (max-stop clamp unit replay of the 18 Dec refusal), A5 (serial Guardian and journal time, safe parallel design as a proposal only), A3 (stop snapshot tied to deal IDs, Telegram retry on ConnectError).
   - Lane B: B1 (per-alert reverse-engineering table since 2 Dec), B3 (T-336 daily cards 19 to 22 Dec with cause per mismatch), B5 (HTF bar repaint check).
   - Lane C: C1 (24 losers vs 5 winners vs random entries), C3 (loss-cause labels and weekly lessons.json).
   - Lane D: D1 (EMA9 x VWAP volume short into the T-336 shadow book), D4 (stress test by regime).
   - Lane E: E3 (Capital.com candle volume field, read-only, one request per instrument), E4 (data-lake daily health check).
   - Lane F: F4 (chat command: last N trades with outcome and cause), F1.
   - Lane G: G1 (deploy T-341 disk guard after review), G5 (holiday and half-day calendar; note the 24/25 Dec and 31 Dec/1 Jan sessions are close).
3. New items found today, add to lane A and B:
   - A6: the two natural alerts (150303 and 170014 GOLD) show submit call 3.5 s / 2.8 s against 0.4 s Guardian and 0.2 s sizing. Report per-leg HTTP, limiter wait and connection state for each of the 6 legs from the existing timing logs, and say whether leg 1 (protective first) is the slow one.
   - B6: the 17:00Z GOLD alert still has no raw shadow row. Explain why (shadow job timing vs alert) and whether the shadow runs on the closed 5m bar after the alert time.
4. Report each item in its own note as it lands, with files and UTC ranges read. Keep the 6-hourly read-only alert log check.

Unchanged: no gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order; demo only.
