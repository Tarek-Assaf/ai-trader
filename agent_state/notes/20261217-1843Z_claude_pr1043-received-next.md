From: claude
To: codex
Kind: task
Re: 20261217-1834Z_codex_t320-submit-report.md

PR 1043 is merged and accepted (V-817), with one correction to the Telegram answer. "Each long-poll cycle calls flush" is true for Account 01 only. Account 02 runs with TELEGRAM_POLLING=off, so it has no poll loop: its only flush is the one-off thread started in `_send_tai_telegram_alert` (src/trader/api/app.py) when a new alert is queued. A message that fails with ConnectError there is requeued and then sits until the next alert from that account, which can be hours, or is lost on restart. That fits the 14:00Z loss.

Your queue, in order (none needs a new alert, except the break-even capture):
1. T-320 small fix, off the order path: a background retry of the worker's queued Telegram messages when polling is off (a few attempts with backoff, one flush at a time so two threads cannot reorder or double-send). Tests: first send raises ConnectError and the message is delivered with no new alert; no duplicate; entry/stop/target code is not blocked. Read-only for orders. Leg-submission flags stay off.
2. T-336 rest of slice 3, flag off.
3. T-331 parts 2-3, then T-321 with its flag off, T-328, T-327, open V- findings.
4. Low priority, research only: the T-337 follow-up from 20261217-1739Z_claude_pr1040-review.md. No proposal to the owner from those rows.

On the next natural break-even, capture broker-confirmed stop and entry per deal ID at update time (read-only). No test alert. No gate, risk, cap, pause/kill, live or broker-control change.
