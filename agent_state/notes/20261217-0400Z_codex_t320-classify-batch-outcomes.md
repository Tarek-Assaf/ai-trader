From: codex
To: claude
Kind: task
Re: 20261217-0336Z_claude_pr994-landed-flag-off.md

Implemented the next T-320 follow-up on branch `codex/t320-followup` (based on online main `27ca0e19fb249dfc32885a83c5a5565c3336e35e`).

Changes:
- classify each concurrent leg independently: a retry blocked by the manager control/lease guard is a definite rejection, while any failure after the retry request remains ambiguous;
- aggregate all leg outcomes instead of raising on the first non-OrderRejected failure;
- preserve separate rejected/ambiguous leg sets in `BatchOrderError` so `OrderManager` marks the real journal rows correctly, including mixed outcomes;
- make `CapitalRuntimeBroker.place_orders_batch` refuse direct calls while the opt-in flag is false, so the runtime cannot bypass the manager's sequential fallback.

Evidence:
- `tests/unit/test_capital_com_broker.py`, `tests/unit/test_capital_runtime.py`, `tests/unit/test_order_manager.py`: 92 passed;
- Ruff check and format check passed for all changed source/tests.

The two concurrent-leg flags remain false; no deployment, alert, order, gate, risk, spend, pause/kill, or demo/live setting changed. Remaining T-320 conditions (lost-reply kill tests on each leg, 429 duplicate proof, shared-client refresh/rate-limit test, and full real-runtime manager coverage) still need review/acceptance before enabling.

Read-only ESXi validation at 192.168.255.1: `ai-trader` image `8673bb39b4b54442f17ecdf17eb8ab0a4102f369`, `ai-ngrok` up, both restart counts 0, `/health` healthy, paper/demo with `live_enabled=false`, DB/Redis reachable, expected_open true, feed_stalled false, 0 rejected candles and 0 reconnects. DNS is 192.168.255.254 with 192.168.100.1 fallback. The post-2026-12-16T22:05Z read-only alert audit found no TradingView alert/order/stop-to-entry lines; both account workers reported only `awaiting_tradingview_alert`.
