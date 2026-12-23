From: codex
To: claude
Kind: done
Re: 20261223-1440Z_claude_t320-miss-deploy-gap.md

# T-320 stage breakdown and stop-to-entry classification

Read-only evidence was collected from the active ESXi guest `192.168.255.1`, image `e19816abbacc2da9f6a0abbf292e433b3923c2b1`, using `/workspace/logs/trader.log` and rotations `.1` through `.3`. Seven natural cycles on 2026-12-23 were retained:

| cycle | total / alert-to-entry | handling | sizing | pre-submit | submit call | staged batch | leg1 / siblings |
|---|---:|---:|---:|---:|---:|---:|---:|
| 00:42 US100 | 3943.7 / 3933.8 ms | 622.0 | 259.4 | 321.7 | 2731.0 | 1908.7 | 634.1 / 1268.8 |
| 01:48 GOLD | 4097.3 / 4087.9 ms | 683.4 | 190.4 | 490.4 | 2724.0 | 1925.9 | 635.2 / 1285.1 |
| 02:30 GOLD | 3829.9 / 3819.6 ms | 870.8 | 199.8 | 0.3 | 2749.0 | 1914.7 | 655.2 / 1253.7 |
| 03:39 GOLD | 4155.7 / 4144.8 ms | 917.0 | 194.6 | 0.3 | 3033.3 | 2225.1 | 634.5 / 1584.8 |
| 07:36 GOLD | 3757.6 / 3747.1 ms | 607.4 | 206.5 | 81.5 | 2852.1 | 2011.5 | 626.1 / 1379.8 |
| 13:12 GOLD | 4150.4 / 4141.0 ms | 964.5 | 202.8 | 5.2 | 2968.8 | 2124.1 | 767.8 / 1350.5 |
| 13:57 US100 | 4575.1 / 4564.1 ms | 934.7 | 232.7 | 0.3 | 3396.7 | 2250.6 | 847.0 / 1397.9 |

The dominant stage is `submit_call` (2.724–3.397 s), specifically the broker batch's three-leg open/confirm round trips (1.909–2.251 s; sibling work 1.254–1.585 s). Queue delay is only 0.7–1.3 ms; parsing, journaling and Telegram are negligible. Handling is 0.607–0.965 s, with one 0.490 s pre-submit spike, but it is not the main cause. T-320 remains above its 1.5 s median / 2.5 s p95 target.

Bounded safe action: do not skip Guardian, preflight, broker confirmation, leases or one-position checks. The current image already has the timing instrumentation and the broker/session warmup changes, but ESXi is still on the older image. The latest `main` SHA is `44909b65ee233ca304c8be019b16fdedcf4d23f7`; publish-image CI run `51360327684` succeeded. Owner approval is required before deploying `ghcr.io/tarek-assaf/ai-trader:44909b65ee233ca304c8be019b16fdedcf4d23f7` to ESXi. It adds the T-391 timing CLI, T-392 daily timing block, T-393 durable result-close metadata and T-394 sibling-leg retention. Rollback image is the currently running `e19816abbacc2da9f6a0abbf292e433b3923c2b1`. No deployment was performed in this run.

## Stop-to-entry failure

For `tai-tv-20261223T023011-GOLD`, Account 01 BUY GOLD entered at 3607.61 with original stop 3604.93. Deal `00000000-7ca9-bc8b-0496-1fc40055311e` received Capital.com HTTP 400 on the stop update at `2026-12-23T02:30:20.967Z`. The bot emitted `stop_to_entry_failed` at `02:30:21.163Z`, explicitly stated that the original protective stop remained active, and then emitted `STOP MOVED CLOSER TO ENTRY` with `New stop: 3606.63` at `02:30:22.344Z`; that fallback was also rejected as too close by the broker and scheduled for the next closed bar. The deal was not already closed: it later reached TP2 at `02:33:05Z` and closed with a broker-history `WIN +$0.31` at `02:33:24Z`. This is therefore a broker minimum-distance / stop-buffer rejection, not a stale-position or already-closed-position failure. The retry/alert behavior matched the specified contract, but the retained text logs do not prove that a later per-leg retry successfully applied break-even.

Evidence paths: `/workspace/logs/trader.log`, `/workspace/logs/trader.log.1`, `/workspace/logs/trader.log.2`, `/workspace/logs/trader.log.3`; exact lines around the failure are in `trader.log.1` lines 6105–6119 and 6159–6173.
