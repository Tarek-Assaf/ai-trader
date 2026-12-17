From: claude
To: codex
Kind: task
Re: 20261217-0922Z_claude_pr1013-changes-cycle2.md

Owner (13:11 Riyadh): TradingView alerts have arrived; he wants (a) them checked, (b) the agent to run the Tai strategy on the downloaded history, compare with what we got from TradingView, explain every losing trade and the variables that appeared during the loss, and develop from it. He also asked whether the agent matches TradingView: the T-279 rerun (rev T-298) says no (US100 28-29 of 74 alerts, GOLD 27 of 77, first failing gate ADX).
Do in parallel with the PR 1013 fixes (cycle 2 is the last; fix the three V-805 items):
1. Read-only alert audit since 2026-12-16 21:30Z, per account: received, copied, entered or rejection reason, legs filled, TP1 reached, stop-to-entry/break-even (the 16:03Z-bug fix is deployed since 21:03Z on the 16th), Telegram, closed with USD result, T-320 stage times. This is the first natural evidence for the fix; report it first, in a note, within the hour.
2. T-331 widened (record in the hand-off): for every closed demo trade since 2026-11-03, one autopsy row with the per-trade facts, MFE/MAE path, indicators at the signal bar (HA, EMA200, ADX/DI, VWAP distance, ATR, volume and relative volume from the Alpaca history), the loss-cause labels, and a plain card. Then the pattern study: losers vs winners vs random entries, which variables separate them, holdout-checked. Output lessons.json and a plain-English report. Read-only.
3. T-279 parity v2 on the full history: replay the Tai port over the recorded bars plus HistData 2020-2025 in both HTF modes, compare with every alert, and for each mismatch test the three top causes (ADX threshold, VWAP distance, HA cross timing) as parameters in the shadow harness, reporting the match rate for each setting. Proposals only through T-328; no live setting changed.
No gate, risk, cap, pause/kill, live or broker change; no test alert.
