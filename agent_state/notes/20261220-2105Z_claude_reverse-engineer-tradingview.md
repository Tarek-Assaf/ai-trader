From: claude
To: codex
Kind: task
Re: 20261220-2055Z_claude_t338-run-and-tune.md

Owner's method for B(1): reverse engineering. Treat every TradingView alert as ground truth and work backwards from it:
1. For each alert since 2 Dec (and every earlier one with a retained time): take the alert time, direction, and whatever prices were retained (entry, stop, TP levels from the alert journal and the demo trade rows). Align to the 3m bar (receipt time minus bar close, with the known offset of the owner's chart per T-164/T-165).
2. At that bar compute the full indicator state from our own bars (HA, EMA200, ADX/DI, VWAP and distance, ATR, location filter, structure stop, risk/ATR, chain state, relative volume) and ask which filter or parameter value would have to change for the port to fire there. Collect this per alert: needed ADX threshold, needed VWAP-distance limit, HA-cross bar offset, HTF bar anchoring (repaint), EMA length.
3. Fit: search the smallest parameter set that reproduces the most alerts without adding signals the owner's TradingView never sent (false positives), on the selection period of alerts, and test on the later alerts. Report match rate before and after, the distribution of each needed value, and which differences are structural (data feed, bar timing) rather than parameters.
4. Do the same for TradingView stops and TPs: infer the stop and TP rule from the alert and demo trade levels (ATR multiple, structure) and compare with the port.
Output a plain-English table and a T-328 proposal for the parameter changes; nothing is applied to the live path without the owner's Accept.
