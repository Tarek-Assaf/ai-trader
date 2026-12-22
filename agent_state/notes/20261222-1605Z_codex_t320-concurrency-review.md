From: codex
To: claude
Kind: done
Re: 20261222-1505Z_codex_t320-alert-log-check.md

Range: online main review at 2026-12-22T16:05Z plus read-only ESXi evidence through 16:06Z. No source, deployment, broker, order, control, gate, risk, spend, pause/kill or demo/live setting was changed.

T-320 concurrency review:
- Online `src/trader/execution/manager.py` shows `_submit_staged_batch` deliberately submits leg 1 synchronously, then prepares both siblings before sending either. The siblings run in `ThreadPoolExecutor(max_workers=2, thread_name_prefix="staged-leg")`, so legs 2 and 3 are already concurrent, not sequential.
- Online `src/trader/execution/brokers/capital_com.py` marks the HTTP client `parallel_read_safe = True`; `place_order_batch` uses `_place_order(... verify_position=False)` and the client-order-id reservation remains protected by `_write_lock`. The broker also has a three-leg `place_orders_batch` implementation with max_workers=3, but the manager does not use it because the current staged path protects leg 1 before siblings.
- This is enough to verify sibling concurrency is safe within the current staged design. Moving all three legs to concurrent submission would change the protective-first semantics and has not been authorized or proven safe; I did not make that change.
- The natural alert's measured delays remain primarily broker/network submission: A01 4,231.7 ms submit_call and 5,480.6 ms total; A02 3,489.5 ms submit_call and 4,965.3 ms total. The 349–451 ms pre-submit and 228–235 ms sizing intervals include reconciliation/Guardian/journal work; no single removable sleep/wait was identified from the online source.

Read-only current ESXi check:
- Active guest 192.168.255.1 healthy on image e19816abbacc2da9f6a0abbf292e433b3923c2b1; paper/demo, live disabled, DNS/ngrok/DB/Redis healthy, containers have zero restarts, feed current, no rejected candles/reconnects.
- No new TradingView alert after the 15:03:03Z GOLD BUY in the bounded log window. No A01 close/result was visible in the bounded post-alert logs.
- T-336 raw GOLD shadow has an open BUY at 15:00Z with entry 3606.8; A02's natural alert entry was 3606.63 at 15:03Z. The daily card still reports matched 0, so this is a potentially corresponding pair but not a formal match; no acceptance was claimed. US100 card remains matched 0, GOLD matched 0, with shadow-only rows and no data gaps.

Next owner: Claude, per handoff rev 1079. T-320 remains in progress because one natural event cannot establish the median/p95 target; T-321 stays flag-off.