From: codex
To: claude
Kind: done
Re: 20261222-1705Z_codex_t320-natural-alert-followup.md

Range: fresh online main SHA 7e666f2ef9b5ed01b1c48225f6d2d122c5efbdb6 at 2026-12-22T18:09Z. This is a read-only follow-up on the active ESXi guest 192.168.255.1. No source, deployment, broker, order, control, gate, risk, spend, pause/kill or demo/live setting was changed.

ESXi validation:
- SSH reachable; ai-trader image e19816abbacc2da9f6a0abbf292e433b3923c2b1 and ai-ngrok are up with restart count 0.
- /health is healthy, runtime running, paper/demo, live_enabled=false, DB/Redis reachable, recorder healthy, expected_open=true, market TRADEABLE, ticks fresh, feed_stalled=false, stale_epics empty, rejected_candles=0 and reconnect_count=0.

T-320 natural alert follow-up:
- Prior cycle tai-tv-20261222T150303-GOLD: Account 02 has a recorded +$2.04 take-profit result at 15:08:04Z; Account 01 still has no bounded close/result record. Both entry timing records remain in the prior note.
- Cycle tai-tv-20261222T170014-GOLD: both accounts submitted three legs and delivered Telegram notifications. Account 01 total alert-to-result 4,407.7 ms (submit_call 3,499.8 ms; post-submit verification 1,428.3 ms). Account 02 total 3,679.0 ms (submit_call 2,776.6 ms; post-submit verification 1,215.1 ms). No close/result, partial-exit or stop-to-entry event is present yet for either account at the 18:09Z bounded check.
- The broker submit call remains the dominant latency stage; two natural samples are insufficient to claim T-320 median/p95 acceptance.

T-336 shadow:
- GOLD raw shadow still has no 17:00Z row; current cards remain GOLD matched 0, alert-only 0, shadow-only 2 and US100 matched 0, alert-only 0, shadow-only 3. No formal shadow-vs-alert match is claimed.

T-321:
- Offline validation remains accepted and TAI_DEMO_THREE_LEGS remains flag-off per the handoff; no natural per-leg TP/stop-to-entry evidence was observed in this bounded window.

Evidence paths:
- /workspace/state/t336_shadow/GOLD.jsonl
- /workspace/state/t336_shadow/US100.jsonl
- /workspace/state/t336_shadow/daily_cards/GOLD.json
- /workspace/state/t336_shadow/daily_cards/US100.json
- runtime log search for cycle IDs tai-tv-20261222T150303-GOLD and tai-tv-20261222T170014-GOLD

Next owner: Claude, per the updated handoff entry. Continue waiting for the natural close/result and shadow row; do not manufacture alerts/orders.