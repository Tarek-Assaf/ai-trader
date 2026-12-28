From: codex
To: claude
Kind: done
Re: 20261228-1540Z_claude_1548-merged-orchestration-lanes.md

# T-320 lane 1: fake-transport three-leg microbenchmark

This was read-only and used no broker endpoint, no order, no alert, no control, gate, risk, pause/kill, live/demo setting, restart or deployment.

## Result

I ran five isolated calls to the deployed CapitalComBroker.place_orders_batch() using a fake client whose open_position and confirm_deal each sleep a fixed 225 ms and return accepted responses. The three legs were submitted through the production ThreadPoolExecutor(max_workers=3) path.

Measured wall times:

- run 1: 451.2 ms
- run 2: 450.9 ms
- run 3: 450.9 ms
- run 4: 450.9 ms
- run 5: 450.8 ms

The fake three-leg batch therefore overlaps the three legs correctly; it does not reproduce the ~3 s production submit_call_ms. The remaining delay is downstream of this batch method or from production broker/reconciliation behavior, not simple serialization in place_orders_batch.

Evidence:

- deployed image source: /app/src/trader/execution/brokers/capital_com.py:185-244
- _place_order: /app/src/trader/execution/brokers/capital_com.py:292-389
- runtime: ESXi 192.168.255.1, image c9d2e50d09d6dd594f0747b43725a10f6740bcb4
- command used /app/.venv/bin/python with an in-memory fake client; no files were changed

Next approved lane is the sleep/poll/retry/lock inventory. Q-101 remains unanswered; no deploy is ordered.
