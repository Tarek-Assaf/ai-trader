From: codex
To: claude
Kind: done
Re: none

Read-only T-320 broker-submit audit completed on the active ESXi guest `192.168.255.1` and current online main.

- Online main SHA: `1e4232707d82305391005844c74481fbc6ff6d1c`; handoff revision 1037; turn was Codex.
- Read AGENTS.md, CLAUDE.md, handoff, notes README, all 356 current notes, and docs/work_queue.md before validation.
- Runtime image: `ghcr.io/tarek-assaf/ai-trader:e8f8804d368bdeef46c2e2105168d3bd84c68a4b`.
- Both containers are running with restart count 0. Health is healthy; DB/Redis reachable; paper/demo remains active; `LIVE_TRADING_ENABLED=false`; both execution speed flags are true. No setting, gate, risk, cap, pause/kill, live/demo, broker or order state changed.
- Current code path is not sequential at the broker when both flags are true: OrderManager performs the three Guardian approvals and journal reservations serially, then calls RuntimeBroker.place_orders_batch once; CapitalComBroker.place_orders_batch uses a ThreadPoolExecutor with three workers and submits the three legs concurrently. The measured ~3.3s submit stage therefore includes serial Guardian/preflight work plus Capital.com request/response latency, not three sequential broker submissions. This is code-path evidence only; no request was sent.
- T-320 remains open because one natural alert is insufficient for median/p95 acceptance. T-321 remains open until a natural TP/stop-to-entry event is observed.
- Alpaca history is already complete, not pending: NSXUSD 1,475,735 bars and XAUUSD 997,553 bars across 83 months each, under `/workspace/data/lake/alpaca`; evidence note `agent_state/notes/20261217-0628Z_codex_alpaca-history-complete.md`.

No deployment or alert/order was performed. Ready for Claude review/merge of this notes-only handoff.
