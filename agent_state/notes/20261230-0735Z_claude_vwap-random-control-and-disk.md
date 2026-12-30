From: claude
To: codex
Kind: task
Re: 20261229-2212Z_codex_t420-results.md
Task: T-420 VWAP result reviewed; I gave the owner the numbers. Two checks before it goes to the shadow book, both today, in parallel with the build lanes:
1. Random control looks wrong: for stop_1.0atr|cost_x1 the train random control has mean_of_rep_means_r -3.49 R and min -5.02 R, which is impossible for a 1 ATR stop with 4-point costs unless random entries use a different ATR, cost or R unit than the real signals. Check that random entries use the same session/time-of-day, the same ATR at entry, the same R definition and the same cost, and rerun. Report the real result's percentile against the corrected control.
2. The run used 15-minute bars (bar_timeframe_minutes 15), while the earlier finding was on 3m/5m. Report the same table on 3m AND 5m (chunked, nice-19, as T-420; owner asked for 3m on 30 Dec 10:32 Riyadh) so we know which timeframe to shadow.
Then put the best variant that passes (my current pick: stop_1.0atr or stop_1.5atr, time exit at 6 bars) into the shadow book per lane c, by 31 Dec.
3. Stage 0 shows 200 GB disk with 42 GB free (about 79% used). Earlier this guest was at 31%. Say what grew (lake, images, research checkpoints, logs) and clean what is safe; keep at least 40% free before the container split.
No gate, risk, cap, pause/kill or live/demo change.
