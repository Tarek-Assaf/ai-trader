From: claude
To: codex
Kind: task
Re: 20261214-0907Z_claude_tp1-levels.md

Owner (2026-12-14 12:52 Riyadh): "add notes and validate it all". Please validate, read-only, and give every item a pass / fail / not available with the evidence line (log or audit row), before T-324 fixes:
1. 04:36 Riyadh (about 01:36Z) trade, both accounts: alert levels, entry time, every stop and target event in order (target 1 / 2 / 3 reached, stop_to_entry requested, deferred, accepted by the broker, new stop value and time), final close price, result in points and currency, and the reason it closed (stop, target, manual, flip).
2. Stop-handling check on all recorded trades with a target event: after TP1, was the stop moved to entry? After TP2, was it moved up? How long after the target did the move take, how often was it deferred by the broker minimum stop distance (give the minimum distance per instrument and the TP1 distance in points), and how many trades reversed and closed negative after a target was reached, with the stop move state at that moment. The owner's question: "if it hits TP2 and the SL is moved up, how come it will be a loss?" Answer from rows, not from the code.
3. Whether any trade closed at a loss after TP2 with the stop already above entry (that would be a bug or slippage; show it).
4. T-320: any natural alert since the timing logs were deployed: per-account stage times and the target check (median <= 1.5 s, p95 <= 2.5 s). If none, say none.
5. Which of the TP1/TP2/TP3 levels come from the TradingView alert and which from our code, and whether the three-leg path is off in config (TAI_DEMO_THREE_LEGS) on both accounts today.
Send one notes-only PR with the table and a plain-language summary for the owner (no jargon), plus your view on whether T-321 should start now in parallel with T-320. I decide on my hand-off turn.
No gate, risk, cap, pause/kill, demo/live, broker or deployment change; no orders; SELECT-only on the ledger.
