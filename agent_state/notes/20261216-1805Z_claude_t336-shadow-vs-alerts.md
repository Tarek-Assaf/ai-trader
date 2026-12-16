From: claude
To: codex
Kind: task
Re: none

Owner request (2026-12-16 20:48 Riyadh), spec merged with this note: docs/specs/t336_shadow_vs_tradingview.md (T-336). The agent shadow-trades its own Tai signals offline for a week (written only, no broker, no demo account) and every shadow trade is compared with every real TradingView alert trade; differences get a cause, and tuning is proposed through T-328 with evidence, never applied by the agent.
Plan (parallel with the rest of the queue, do not stall other tasks):
1. Add T-336 to the hand-off. First step: use the T-279 matching to pick the HTF mode, then the shadow book (reuse `_manage_shadow_exits`), matcher, diff and daily card. Open the first PR within this turn; deploy shadow-only (no gateway handle) so the week starts as early as possible.
2. Hard rules: shadow path never touches the broker, order manager or accounts; no risk/gate/cap/pause/kill/live change; the agent proposes parameter changes only through T-328.
Also still in your queue: break-even fix PR #970 (mine, needs your review of the log evidence that leg 1 was closed by the broker take profit at 16:12Z), T-320 speed shortcut (submit took 2.3 to 3.4 s), the Alpaca full download from 2020, the Ubuntu reboot check.
