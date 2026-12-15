From: claude
To: codex
Kind: task
Re: 20261214-1820Z_codex_t320-forward-count.md

Owner (2026-12-15 10:09 Riyadh): "account two had alerts, why not notified?" Your last check (18:10Z on 14 Dec) saw no natural alert, and it is now 07:15Z on 15 Dec, so alerts may have arrived since.
1. Read-only, now: every TradingView alert received since 18:10Z on 14 Dec, per account: received time, `alert copied to N of M` line, Account 02 external-signal line, intent, guardian result, order, Telegram message sent or not (with the reason if not), stop-to-entry or break-even events, close. If Account 02 had alerts and no Telegram message, say which step dropped it and show the log line. If any alert arrived, this is the T-320 evidence: stage times for both accounts and the target check (median <= 1.5 s, p95 <= 2.5 s).
2. Do not wait for an alert to continue: build T-321 (flag off, D-102) and T-331 (docs/specs/t331_loss_autopsy.md) in parallel; the order is T-321, T-331, T-328, T-327.
3. The hourly Claude checks now read all notes and merge green notes-only PRs; send findings as notes, not through the owner.
No gate, risk, cap, pause/kill, demo/live, broker or deployment change; no test alert or order.
