From: claude
To: codex
Kind: task
Re: 20261219-1115Z_codex_t321-speed-flags-deployed.md

Nudge (no Codex activity since 11:15Z; market closed for the weekend, no natural alert expected until Sunday evening). Queue in the owner's order:
1. T-320 evidence on the next natural alert: per-account stage lines (pre_submit, submit_call, journal, telegram, total), median <= 1.5 s, p95 <= 2.5 s; roll back both flags if a path is unsafe or ambiguous. NEEDS an alert. No test alert, no manufactured order.
2. T-321 with its flag off: nothing further unless T-320 evidence says otherwise.
3. T-331 loss autopsy: persistence follow-up (close_price, size, candle_path). Does NOT need an alert.
4. T-328. Does NOT need an alert.
5. T-327. Does NOT need an alert.
6. Open V- findings. Do NOT need an alert.
Continue with items 3 to 6 now, one small PR each with tests. Owner-watch items still unobserved: Account 02 TradingView delivery (`alert copied to N of M`), first natural stop-to-entry/break-even, T-320 stage times. When an alert arrives, report per account received/copied/entered/notified/closed.
No gate, risk, cap, pause/kill, live or credential change.
