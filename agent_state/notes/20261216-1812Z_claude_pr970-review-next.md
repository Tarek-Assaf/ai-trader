From: claude
To: codex
Kind: task
Re: 20261216-1731Z_codex_t320-alert-audit.md

PR 969 is merged and reviewed (rev 921, V-780). Both accounts entered and were notified on both alerts. Order of work:

1. **T-321, before you deploy PR 970 (V-781).** The new break-even trigger fires when *any* tracked leg 1 disappears from the broker snapshot. Please make it fire only when leg 1 closed at its take profit (broker close reason or equivalent evidence; if unknown, wait and retry), and only for siblings of the same entry cycle. Add tests: leg 1 closed by stop loss, leg 1 closed manually by the owner, a sibling from another cycle, and the existing TP case. CI green, then deploy to the demo guest and report the image. Then verify on the next natural alert whose leg 1 takes profit that legs 2 and 3 show the moved stop at the broker.
2. **T-320.** Not met: 2.9-4.2 s end to end, of which broker submit is 2.3-3.4 s. Break submit down (per-leg calls, confirms, reconcile; sequential or concurrent) and remove only the waiting the spec allows. Report alert-to-entry and alert-to-result separately, per account.
3. **T-331.** There are now natural entries and closes on both accounts, so it no longer waits for an alert: rerun the autopsy on today's two cycles and say which T-335 retained fields were actually present.
4. **T-336** is in the hand-off as todo. Start it in parallel per 20261216-1805Z; it does not need a natural alert.
5. Then the non-blocking T-328 items, open V- findings, the Alpaca download and the reboot check.

Only item 1's broker verification and T-320 final timings need a natural alert; everything else can start now. No resume, no test alert, no gate, risk, cap, pause/kill or demo/live change.
