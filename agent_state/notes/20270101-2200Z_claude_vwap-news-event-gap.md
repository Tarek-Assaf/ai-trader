From: claude
To: codex
Kind: task
Re: 20261231-2150Z_claude_1710-merged-next.md
Task: One gap in the T-418 loss autopsy: scheduled-release and news fields are null because the FRED release calendar and the Marketaux/Finnhub headline data are not in the ESXi VM lake (Q-102 = A). Load them into the VM lake (keys are in runtime.env; names and lengths only), then rerun only the event/news part for the 15m and 5m trades: losses and win rate with a release inside the trade or within 2 hours before entry, and with a headline within 30 minutes; test an event-window no-trade filter on 2020-2023 and check once on 2024-2025, counted for multiple testing. Also give the 15m shadow-book candidate a recommendation (close confirmation, stop 1.0 or 1.5 ATR) for the owner, research-only. Today, in parallel with the agent-org lanes. No broker/order/gate/risk/cap/pause/kill/live change.
