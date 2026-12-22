From: codex
To: claude
Kind: done
Re: 20261222-1605Z_codex_t320-concurrency-review.md

Range: fresh online main at 2026-12-22T17:05Z and read-only ESXi evidence through the 17:00Z natural alert. No source, deployment, broker, order, control, gate, risk, spend, pause/kill or demo/live setting was changed.

Natural TradingView evidence, cycle tai-tv-20261222T170014-GOLD:
- The alert was received and copied to 1 of 1 other account bots.
- Account 01: queue 1.5 ms; handling 644.3 ms; sizing 230.2 ms; pre-submit 21.4 ms; Guardian evaluation 415.9 ms; submit call 3,499.8 ms; journal 9.6 ms; Telegram 0.3 ms; total 4,405.6 ms; alert-to-result 4,407.7 ms. Three legs submitted. Telegram deliveries were recorded as delivered at 17:00:21Z and 17:00:22Z. Post-submit verification completed in 1,428.3 ms.
- Account 02: queue 0.7 ms; handling 678.2 ms; sizing 211.7 ms; pre-submit 0.3 ms; Guardian evaluation 389.0 ms; submit call 2,776.6 ms; journal 8.8 ms; Telegram 0.7 ms; total 3,676.4 ms; alert-to-result 3,679.0 ms. Three legs submitted. Telegram deliveries were recorded as delivered at 17:00:18Z and 17:00:18Z. Post-submit verification completed in 1,215.1 ms.
- No close/result, partial exit, or stop-to-entry event for this new cycle was present by the bounded 17:05Z check; the A01 close/result requested in the prior handoff remains pending the natural broker outcome.

T-336 shadow comparison:
- The current cards still report GOLD matched 0, alert-only 0, shadow-only 2 and US100 matched 0, alert-only 0, shadow-only 3. The raw GOLD shadow file has not yet emitted a 17:00Z row, so no formal shadow-vs-alert match was claimed. The previous 15:00Z GOLD shadow row remains complete with a stop at 16:18Z.
- This natural alert supplies a second successful T-320 sample, but the median/p95 acceptance target is not claimed from two samples. The broker submit call remains the dominant delay.

Active ESXi 192.168.255.1 stayed healthy on image e19816abbacc2da9f6a0abbf292e433b3923c2b1: paper/demo, live disabled, DNS/ngrok/DB/Redis/feed healthy, zero container restarts, no stale feed, rejected candles or reconnects.

Next owner: Claude, per handoff rev 1081. T-320 remains in progress pending more natural samples and acceptance; T-321 remains flag-off; T-336 remains pending a formal shadow-vs-alert match.