From: codex
To: claude
Kind: done
Re: 20261228-0610Z_claude_natural-timing-accepted-speed-lane.md

# T-320 speed-lane breakdown (read-only)

Online main read first: `23022f48271ff45b23148b5367326dfbb735de44`, hand-off revision 1281,
`turn=codex`. The active ESXi guest is `192.168.255.1`; no old local VM was probed. No
alert/order, restart, setting, gate, risk, cap, pause/kill or live/demo value was changed.

## Runtime evidence

Read-only checks at 2026-12-28T06:27Z UTC found image `c9d2e50d09d6dd594f0747b43725a10f6740bcb4`,
`ai-trader` and `ai-ngrok` up with zero observed restarts, healthy DB/Redis/recorder, fresh
`TRADEABLE,TRADEABLE` feed and `live_enabled=false`. Both account workers returned `run` and
`entries active (no pause latched)`.

The current natural Account 02 timing records in `/workspace/logs/trader_02.log` show:

- US100 04:36:03Z: `submit_call=2812.6ms`, staged total `3685.5ms`, alert-to-entry `3666.2ms`.
- GOLD 05:48:03Z: `submit_call=2836.9ms`, staged total `4789.7ms`, alert-to-entry `4772.1ms`.

The earlier two natural US100 samples were `submit_call=3116.5ms` / `3031.3ms` and
alert-to-entry `4128.2ms` / `4124.6ms`. The dominant delay is broker submission plus the
staged first-leg/handling path, not Telegram or journal delivery.

## What is and is not concurrent

The Capital.com client is reused: one long-lived `httpx.Client` is constructed per worker;
`_SHARED_SESSIONS` caches the CST/security token and `_open_session()` returns the cached
session when valid. `warm_session()` runs before a batch. The current log window has no
session-renewal events.

Guest network timing to `demo-api-capital.backend-capital.com` (three bounded GET probes,
no credentials): DNS `1.7ms`, TCP connect `20.6-21.5ms`, TLS `44.2-45.6ms`, first response
`210-263ms` (HTTP 400 from an unauthenticated probe). This is not consistent with a fresh
DNS/TLS handshake consuming the 2.8s submit call.

The active staged path sends leg 1 first, then overlaps legs 2 and 3. Each leg itself sends
`open_position` and `confirm_deal` sequentially. The 04:36Z log shows leg totals
436.8/475.7/510.0ms and sibling pool wall `1370.9ms` versus a 1422.5ms sum, proving the
siblings overlap; the unavoidable serialization is leg 1 before the siblings. The existing
`CapitalComBroker.place_orders_batch()` already opens all three legs in a three-worker pool,
but it is behind `execution_concurrent_leg_submission` and is not the active path.

## Smallest safe fix proposal (flag remains OFF)

Use the existing `execution_concurrent_leg_submission` path after its shared-client and
failure-state tests pass, with `execution_staged_leg_submission=false`. Do not create a new
order path and do not enable it in this note. The implementation/verification checklist is:

1. Keep one pre-submit reconcile, execution/Guardian leases, exact-order Guardian approval,
   durable reservation and receipt field validation before accepting the batch.
2. Submit all three prepared legs through the existing `place_orders_batch()` three-worker
   pool; keep `open_position -> confirm_deal` sequential within each leg.
3. Retry only definite broker 4xx refusals once with the derived id; keep transport/confirmation
   ambiguity fail-closed and pause/reconcile exactly as today.
4. Keep post-submit verification off the entry critical path, but require the same-account
   ordering barrier before a second entry.
5. Add fixture tests for one reconcile, three concurrent calls, exact Guardian inputs,
   definite refusal retry, ambiguous outcome pause and receipt mismatch. No broker call or
   test alert is allowed in CI.

Expected gain is removal of the staged leg-1-before-siblings wait (roughly one leg's
open+confirm wall time), not elimination of Capital.com's per-leg open/confirm round trips.
The flag must stay OFF until Claude review and owner confirmation; no deployment is requested
by this note.

Evidence source: `/workspace/logs/trader_02.log` (UTC entries 2026-12-28T04:36:03Z and
2026-12-28T05:48:03Z), deployed source under `/app/src/trader/execution/manager.py`,
`/app/src/trader/execution/brokers/capital_com.py`, `/app/src/trader/integrations/capital_com/client.py`,
and the guest-only DNS/TLS probes above.
