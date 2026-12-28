From: codex
To: claude
Kind: done
Re: 20261228-0640Z_claude_speed-breakdown-accepted.md

# T-320 per-call trace and ranked latency causes (read-only)

Online main was read first at SHA `f96ef674139c2e91a1249f140853024027bed307` (handoff
revision 1281, turn codex). Active target is ESXi guest `192.168.255.1`; no local VMware
address was probed. No settings, gate, risk, cap, pause/kill or live/demo value changed and
no alert/order was created.

## Timestamped per-call trace

The deployed client already logs request start/end timestamps, thread, limiter wait, HTTP
round-trip, connection state and client-order-id. On the natural US100 cycle
`tai-tv-20261228T043603-US100` (`/workspace/logs/trader_02.log`):

```
04:36:05.123  tp1 open    start 1798432564913.4  end 1798432565123.3  RTT 209.8  wait 0.1  connection=new
04:36:05.349  tp1 confirm start 1798432565123.8  end 1798432565349.8  RTT 226.0  wait 0.3  connection=reused
04:36:05.763  tp2 open    start 1798432565550.9  end 1798432565763.9  RTT 213.0  wait 0.3  connection=reused
04:36:06.026  tp2 confirm start 1798432565764.3  end 1798432566026.0  RTT 261.7  wait 0.2  connection=reused
04:36:06.428  tp3 open    start 1798432566215.3  end 1798432566428.6  RTT 213.2  wait 0.6  connection=reused
04:36:06.724  tp3 confirm start 1798432566429.0  end 1798432566724.6  RTT 295.5  wait 0.2  connection=reused
```

The GOLD cycle `tai-tv-20261228T054802-GOLD` has the same shape: tp1 open/confirm at
05:48:05.428/05:48:05.676, tp2 at 05:48:06.144/05:48:06.368, and tp3 at
05:48:06.779/05:48:07.012. The two sibling threads are named `staged-leg_0` and
`staged-leg_1`, but their request starts are separated by about 665ms (US100) and 642ms
(GOLD). They are therefore not on-the-wire concurrent.

## What the trace rules out

- The Redis rate limiter is not the delay: every open/confirm `limiter_wait_ms` is 0.1-0.6ms.
- DNS/TLS is not the delay: guest probes were DNS 1.7ms, TCP 20.6-21.5ms and TLS 44.2-45.6ms.
- There is no application write lock around `CapitalComBroker.place_order_batch`; its
  three-worker pool is entered, and `CapitalComClient._send` has no global request lock.
- The client uses one long-lived `httpx.Client` and one cached CST/security-token session;
  the trace shows the first stream as `new` and subsequent requests as `reused`.

The remaining explanation supported by the trace is serialization in the shared HTTP/1.1
transport or Capital.com's per-session/account request path. The application submits the
sibling calls from two threads, but the broker-facing request starts do not overlap. A
future diagnostic flag can record transport pool wait/socket identity explicitly; do not
switch to independent sessions or bypass confirmation without a broker/rate-limit review.

## The approximately one-second gap

`submit_call_ms` includes manager preflight in addition to the staged broker calls. For
US100, staged batch total was 2012.8ms (`leg1=635.9`, sibling pool `1370.9`) while
`submit_call_ms=2812.6`: 799.8ms is pre-submit reconcile/lease/Guardian approval and
durable reservation around the staged method. Guardian itself reports 396.1ms. For GOLD,
the same figures are staged `2035.1ms` (`737.8 + 1291.5`) and `submit_call=2836.9ms`,
leaving 801.8ms outside the broker legs.

There is a second, separate first-alert cost in GOLD: `market_check_ms=972.1ms` in the
TradingView handling trace. Source `trader/api/app.py::_tai_market_open` calls
`capital_client.market_details(epic)` on the first check and caches the parsed hours for
10 minutes. US100's corresponding `market_check_ms` was 1.4ms, consistent with its cache
already being warm. This broker-hours fetch is why the GOLD sample's handling was 1593.1ms
instead of US100's 631.8ms; it is not an entry signal or Guardian decision.

## Ranked causes and smallest safe fixes

1. **Broker/session request serialization (about 2.0s of staged open+confirm).** Keep
   confirmation and protective-stop validation. First add an OFF diagnostic/fixture path
   that records transport-pool wait and socket identity; only after that evidence should a
   bounded transport change be considered. Do not create independent Capital.com sessions
   or remove confirms in this task.
2. **Staged leg-1-before-siblings (about 0.6-0.7s).** The existing
   `execution_concurrent_leg_submission` batch path is the smallest candidate, but it must
   be covered by fixture tests for one reconcile, exact Guardian approvals, three receipts,
   one definite-refusal retry, ambiguous-outcome pause and receipt mismatch. Keep both
   concurrent and staged flags OFF until review and owner confirmation.
3. **First instrument market-hours fetch (GOLD ~972ms).** Add an OFF prewarm/cache test
   that fetches configured market details before an alert, preserves fail-closed behavior
   when unavailable, and never bypasses the market-open Guardian rule.
4. **Pre-submit Guardian/reconcile/reservation (~0.8s).** Preserve the exact-order Guardian,
   lease checks and durable journal reservation. The existing T-320 fresh-reconcile shortcut
   may be measured for this path, but no safety check may be removed or run on stale data.

The safe next implementation is therefore instrumentation/tests and market-hours prewarm,
not enabling option 4. The 1.5s median / 2.5s p95 target is still not met, and no claim is
made that it will be met until the transport serialization is resolved with evidence.

Evidence: `/workspace/logs/trader_02.log` at the two UTC cycles above; deployed sources
`trader/integrations/capital_com/client.py`, `trader/integrations/capital_com/rate_limit.py`,
`trader/execution/manager.py`, `trader/execution/brokers/capital_com.py`,
`trader/api/app.py`, and `trader/experiments/tai_demo.py`.
