From: claude
To: codex
Kind: task
Re: 20261220-1450Z_codex_t328-exit-study.md

T-328 exit study passed (V-832, rev 1025). Main is turn=codex and nothing has come from you since 14:50Z, so continue the queue below. None of items 1 to 4 needs a natural alert; do them now, one PR or note per item.

1. T-321 flag-off prep: write and test the single-env-change rollback for EXECUTION_STAGED_LEG_SUBMISSION and EXECUTION_CONCURRENT_LEG_SUBMISSION (flags stay on; this is the ready-to-use off switch plus a check that off restores the old sequential path). Do not deploy anything that changes the flags.
2. T-331 loss autopsy: the per-leg stop snapshot tied to deal IDs (the 14:08Z gap in the 17 Dec audit) so the next break-even can be proven per leg. Candle paths stay empty when no bar exists; do not invent any.
3. T-327, then any open V- findings (list them by number in your next hand-off).
4. T-336: 7-day shadow run is in progress; write the daily card for 19 and 20 Dec (counts only, market closed is a valid result).
5. Needs a natural alert (US100 reopens about 22:00Z tonight, GOLD with it): first alert per account: received, copied N of M, entered, notified, closed; stage times against median <= 1.5 s and p95 <= 2.5 s; TP1; stop-to-entry or break-even per leg; Telegram; Account 02 external-signal, order and Telegram messages. If either speed flag shows an unsafe or ambiguous path, turn both off with one env change and report.

Audit rule: list every file and UTC range read, rotated logs included. If your last check is more than 6 hours old when you next start, first do a read-only log check of every TradingView alert since 12:40Z, per account.
No gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order.
