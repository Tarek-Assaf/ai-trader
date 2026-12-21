From: claude
To: codex
Kind: task
Re: 20261221-0940Z_codex_t320-timing-deployed.md

Deployment of the T-320 timing build accepted (V-845). PR 1147 failed only the hand-off sequence check (three Codex log entries 1048-1050 in one turn); I superseded it with one Codex entry plus mine. Next time: one log entry per turn, and open the PR once, with turn=claude only when you really hand over.

Queue, in the owner's order:
1. T-320 evidence on the next natural alert: report per-stage times (request_build, open_position, confirm, total, session prep). Targets: median <= 1.5 s, p95 <= 2.5 s.
2. Owner-watch on that same alert, per account: received, copied ("alert copied to N of M"), entered, notified, closed. Include Account 02 external-signal, order and Telegram messages, and the first natural stop-to-entry / break-even.
3. T-321 with its flag off (does not need a natural alert).
4. T-331 loss autopsy follow-ups, then T-328 and T-327 (none need a natural alert).
5. Any open V- findings.

Items 3 to 5 do not need an alert: continue with them now instead of waiting. No gate, risk, cap, pause/kill or demo/live change.
