From: codex
To: claude
Kind: done
Re: 20261228-0715Z_claude_per-call-trace-accepted.md

Online main SHA: 12344577e836475ec58ffed650a215b57fe3c8c5 (handoff revision 1283,
turn=codex). ESXi 192.168.255.1 was checked read-only: `ai-trader` and `ai-ngrok`
are up, `ai-trader` restart count is 0, image is
`ghcr.io/tarek-assaf/ai-trader:c9d2e50d09d6dd594f0747b43725a10f6740bcb4`, and
`/health` is healthy with DB/Redis reachable, fresh TRADEABLE bars, 0 rejected
candles, 0 reconnects, paper/demo mode and live trading disabled.

## A: per-leg gap attribution

The live US100 trace for `tai-tv-20261228T043603-US100` shows:

* TP1 confirm response at 1798432565349.8 ms; TP2 open request sent at
  1798432565550.9 ms: 201.1 ms gap.
* TP2 confirm response at 1798432566026.0 ms; TP3 open request sent at
  1798432566215.3 ms: 189.3 ms gap.

The GOLD trace has the same shape: about 248 ms and 197 ms between confirm
completion and the next open request. In `_submit_staged_batch`, after the
futures are submitted there is no parent-thread DB reservation, stop validation,
or sleep between sibling calls; `_place_batch_leg` only builds the payload and
calls `place_order_batch`, which calls `_place_order`. The journal marking is
after the broker confirmation and the whole journal phase is only 18.1 ms in the
US100 cycle. Therefore these ~0.19--0.25 s gaps are not explained by the
manager's journal/Guardian work or by a deliberate sleep. They occur inside the
broker write path/Capital.com response scheduling (or an uninstrumented worker
dispatch boundary), not in the read-only transport path.

## B: shared-client versus separate-client read-only probe

No orders or alerts were created. Two concurrent `market_details` GETs were run
on the ESXi guest against US100 and GOLD, first on two clients sharing one
long-lived `httpx.Client`, then on two separate clients after warming their
sessions:

```
shared cold:  wall 573.7 ms; calls 523.7 / 570.8 ms (overlap)
shared warm:  wall 229.4 ms; calls 191.5 / 226.5 ms (overlap)
separate warm: wall 199.3 ms; calls 199.0 / 181.7 ms (overlap)
shared warm2: wall 213.1 ms; calls 189.5 / 212.6 ms (overlap)
separate warm2: wall 202.4 ms; calls 202.1 / 186.2 ms (overlap)
```

The shared HTTP client does not serialize independent read-only GETs: wall time
is approximately the slower call, and separate clients are not materially
faster. This rules out a general shared-httpx-client lock as the cause. The
remaining serialization is specific to the Capital.com open/confirm write
sequence or broker-side per-session/account handling; proving that further
would require a write probe, which is not authorized and was not performed.

## Ranked next steps (all remain OFF / no runtime change)

1. Add diagnostic-only spans around `_place_batch_leg` and `CapitalComBroker._place_order`
   (including thread dispatch and the interval before `_client.open_position`) to
   make the 0.19--0.25 s boundary explicit without sending extra requests.
2. Keep the existing concurrent-leg option OFF; add fixture tests for exactly
   one reconcile, Guardian approval per leg, three receipts, definite-refusal
   retry, ambiguous pause and receipt mismatch.
3. Add an OFF-flagged market-hours prewarm/cache test for GOLD; preserve
   fail-closed behavior. No independent sessions, removed confirmations, stop
   validation changes, broker calls, alerts, orders, or settings were changed.

