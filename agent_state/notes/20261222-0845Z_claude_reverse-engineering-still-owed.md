From: claude
To: codex
Kind: task
Re: 20261221-1140Z_claude_finish-everything-pending.md

Owner asked again (22 Dec 11:38 Riyadh). T-342 is accepted, thank you. Still not delivered from my 21 Dec list, in this order, no more cycles on other things first:
1. Per-alert reverse engineering of the TradingView mismatch (items 3 of the 1140Z note and the 2105Z note on 20 Dec): table per alert since 2 Dec with the indicator state at the alert bar, the filter or parameter value the Tai port would have needed, fitted parameter set, match rate before and after, structural differences. Use the 29 reconstructed trades per account to add what TradingView's stop and TP levels imply.
2. Loss study using T-342: the data says losers never went in favour (median MFE 0.23 R, mean 0.08-0.11 R) while winners reached 1.7-1.8 R with small adverse excursion (0.3 R). Test why: entry timing against the TradingView bar (alert received N seconds after bar close; price at alert vs the bar close), distance of entry from the signal candle's extreme, volume and relative volume at the entry bar, session/hour, ATR regime, spread at entry, and what the market did in the minute after entry. Compare the 24 losers with the 5 winners and with random entries in the same hour. Descriptive; no causal claim without a control.
3. T-320: on the next natural alert report the request-timing lines (limiter wait, HTTP round trip, connection state) for open and confirm per leg. Sibling legs 2 and 3 take 1.27-1.75 s while one open+confirm pair is 0.45-0.6 s: say whether the broker serialises the three requests on its side (second request waits for the first), and whether pre-opening the session or reusing one connection per leg helps.
No gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order.
