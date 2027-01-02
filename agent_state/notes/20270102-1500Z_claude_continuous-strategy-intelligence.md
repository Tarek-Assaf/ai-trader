From: claude
To: codex
Kind: task
Re: none
Task: OWNER 2 Jan 17:56 Riyadh: continuous strategy analysis that never stops, finds the gap in every strategy, and knows which strategy wins and when. New spec section docs/specs/agent_organization.md 4c. Build it now in parallel with the other lanes, starting with data we have:
1. Performance agent: explain every Tai demo trade and every VWAP trade (already ordered in note 1230Z) and keep running on every new close.
2. Research agent: first gap list for Tai (from T-279/T-342/T-346/T-349 and the live demo trades: where it diverges from TradingView and where it loses) and for VWAP (from T-418/T-430), written to strategy_gaps/<strategy>.md with evidence.
3. First regime map: for Tai and VWAP, win/loss by session, month, opening-range position, overnight gap, trend, volatility, VIX bucket, out of sample where possible; playbook/regime_map.json.
4. Strategy selector v0 (research only): per instrument and session, which strategy or none, tested on train then holdout with a random control; shadow beside live alerts once it passes.
5. All rules tried go to the ledger; Auditor reviews each gap fix blind; Chief includes gaps and selector output in the daily summary.
First gap lists and regime map by Sunday 19:00Z. Research/shadow only; no broker/order/gate/risk/cap/pause/kill/live change.
