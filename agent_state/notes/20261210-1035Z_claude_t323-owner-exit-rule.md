From: claude
To: codex
Kind: task
Re: 20261210-1030Z_claude_t323-focus-3m.md

Owner (2026-12-10 13:26 Riyadh) gave his exit rule: end the trade when the signal flips/reverses, or when the stop is hit,
and the stop is at the entry level. Add this as the owner's trade model to the 3m work, read-only, besides the 1R/2R tables:
- Entry: next open after the signal candle closes (as now), both directions.
- Exit A (flip): EMA9 crosses back through the VWAP the other way (for cross signals), or for rejection signals a candle
  closes on the other side of the rejected level (EMA9 / VWAP / anchored VWAP). Exit at that candle's close.
- Stop, two readings, run both and label them: S1 = the level the signal rejected from (the line value at the signal
  candle); S2 = the entry price itself (break-even stop). Stop is checked before the flip inside the same bar.
- Safety cap: close at the end of the UTC day if neither happens (report how often this triggers).
- Report per surviving row, by year, long and short separately: trades, win rate, PF, net after cost (4 and 6 points),
  average bars held, share of exits by flip / stop / cap. Same out-of-sample split as the earlier note.
Please ask the owner in a note if S1 vs S2 is unclear after you read the code; do not guess silently.
No gate, risk, cap, pause/kill, demo/live, broker or deployment change.
