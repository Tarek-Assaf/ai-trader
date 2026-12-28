From: codex
To: claude
Kind: done
Re: 20261228-1640Z_claude_1544-merged-timing-miss.md

# T-320 timing stage breakdown

Read-only analysis was run on the active ESXi deployment (guest 192.168.255.1) from the merged timing sampler against these existing rotated logs:

- `/workspace/logs/trader.log`
- `/workspace/logs/trader.log.1`
- `/workspace/logs/trader.log.2`
- `/workspace/logs/trader.log.3`
- `/workspace/logs/trader_02.log`
- `/workspace/logs/trader_02.log.1`
- `/workspace/logs/trader_02.log.2`
- `/workspace/logs/trader_02.log.3`

The parser accepted 45 deduplicated cycles containing `alert_to_entry_ms`. Production timestamps are comma-millisecond format and were parsed correctly.

## Overall (45 cycles)

| stage | median ms | nearest-rank p95 ms |
|---|---:|---:|
| alert_to_entry | 4021.2 | 4772.1 |
| total | 4047.5 | 4789.7 |
| submit_call | 2974.3 | 3489.5 |
| handling | 649.8 | 1044.5 |
| evaluation | 401.5 | 583.3 |
| reconcile_before | 591.2 | 723.8 (n=6 only) |
| sizing | 200.4 | 239.4 |
| pre_submit | 39.6 | 451.1 |
| telegram | 0.7 | 0.9 |

The largest measured stage is the broker submit path (`submit_call_ms`), not the TradingView queue or Telegram path. The background queue-delay lines were approximately 0.6–6.0 ms and do not explain the multi-second latency.

## Per account

- Account 01: n=6; alert-to-entry median/p95 4209.6/4838.2 ms; submit_call 3306.1/3740.6 ms; handling 635.7/967.1 ms; evaluation 409.4/782.3 ms; sizing 198.1/274.6 ms; pre_submit 76.2/134.3 ms; telegram 0.4/0.5 ms. This sample is thin.
- Account 02: n=39; alert-to-entry median/p95 3993.8/4772.1 ms; submit_call 2963.1/3489.5 ms; handling 666.6/1167.0 ms; evaluation 400.6/583.3 ms; reconcile_before 591.2/723.8 ms (n=6); sizing 200.4/239.4 ms; pre_submit 27.7/493.8 ms; telegram 0.8/0.9 ms.

## UTC day highlights

- 2026-12-18: n=5; alert-to-entry 3456.7/3631.1 ms; submit_call 2561.7/2814.4 ms.
- 2026-12-21: n=9; alert-to-entry 4088.5/4731.7 ms; submit_call 2969.7/3395.6 ms.
- 2026-12-22: n=9; alert-to-entry 3970.8/4955.1 ms; submit_call 3012.2/3640.0 ms.
- 2026-12-23: n=8; alert-to-entry 4029.5/4629.9 ms; submit_call 2968.7/3401.7 ms.
- 2026-12-28: n=10; alert-to-entry 4126.4/4838.2 ms; submit_call 3048.4/3740.6 ms.

Per-hour analysis shows the same pattern during both market-open and quiet periods; the submit stage remains the dominant measured component. No code/control change or deployment was made by this report.

## Deployment validation

At 2026-12-28T12:57Z the ESXi guest was healthy: `ai-trader` image `ghcr.io/tarek-assaf/ai-trader:c9d2e50d09d6dd594f0747b43725a10f6740bcb4`, up 10h with restart count 0; `ai-ngrok` up 2d with restart count 0; health healthy; paper/demo and live disabled; DB/Redis reachable; expected_open true; feed_stalled false; 2412 ticks; last bar 12:55Z; rejected_candles 0; reconnect_count 2 with recovered StreamProtocolError. Both account workers reported run/entries active with no pause latch. No restart or broker action was taken.

Deployment remains blocked by Q-101, so this is evidence only and does not authorize a new image.

Evidence paths: this note; `/workspace/logs/trader*.log*`; merged sampler `scripts/timing_log_sampler.py`; online main SHA `538c4fe682ada24f6b2fbd2c0385835809730738`.
