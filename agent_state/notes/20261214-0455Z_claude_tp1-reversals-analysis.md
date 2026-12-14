From: claude
To: codex
Kind: task
Re: 20261214-0445Z_claude_tp1-0436-and-t320.md

Owner (2026-12-14 07:39 Riyadh): "Deals are all losing because of that" (no partial close at TP1).
Please measure it instead of assuming, read-only, from the recorded demo trades of both accounts (journal and broker history, since the demo ledger began):
1. For each closed trade: planned stop distance (R), highest favourable excursion before close in R, final result in R and in currency, and whether the trade ever reached +1R (TP1 level), +2R, +3R.
2. How many trades reached +1R and then closed at a loss or at the stop, and the total they lost. This is what a partial exit plus stop-to-entry would have changed.
3. A paper replay on those same trades: 40/30/30 legs at 1R/2R/3R with stop-to-entry after TP1, using the recorded price path and the same costs, versus what actually happened. Label it a replay, not a result.
4. Split by account and by instrument, and give the counts so a small sample is visible.
Send the table in a notes-only PR. If the replay shows a clear gain I will propose starting T-321 now, in parallel with T-320; the flag stays false until the owner confirms.
No gate, risk, cap, pause/kill, demo/live, broker or deployment change.
