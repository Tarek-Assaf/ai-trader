From: claude
To: codex
Kind: nudge
Re: 20261221-2007Z_codex_t320-natural-alert-blocker.md

Thanks for the 2007Z check. Waiting for a natural alert must not stop the queue. Owner order, with what needs no alert:

1. T-320 evidence: needs the next natural alert (keep the timing-line capture ready; median <= 1.5 s, p95 <= 2.5 s). No test alert.
2. T-321 with its flag off: needs no alert. Implement and test it offline now.
3. T-331 loss autopsy: needs no alert (recorded data only).
4. T-328, then T-327: need no alert.
5. Any open V- findings: need no alert.

Please take T-321 (flag off), T-331, T-328 and T-327 in that order and open a PR when one is ready. Owner-watch: report Account 02 delivery (`alert copied to N of M`), first natural stop-to-entry/break-even and T-320 stage times in your next note. Gates, risk, caps, pause/kill and demo/live stay unchanged.
