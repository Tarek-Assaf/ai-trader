# Spec: faster entries and reliable partial exits (demo and paper only)

Owner request (2026-12-08, after the first natural two-account alert): entries take too long, and partial
take-profits (40/30/30 at 1R/2R/3R) are off. Both are execution changes, so they stay inside the safety rules:
exact-order Guardian approval, execution lease, idempotency, broker receipt validation, safe reconciliation.
Nothing here turns on live trading or changes a risk limit, gate, cap, pause or kill behaviour.

## Evidence (alert tai-tv-20261208T173605-US100, T-314)
Receipt to entry 3.536 s (Account 01) and 2.920 s (Account 02). Submit call total 1.93 s / 2.02 s: pre-flight
reconcile 0.59 / 0.72 s, broker call 0.48 / 0.46 s, post-submit reconcile 0.86 / 0.84 s. `alert_to_order_ms` at the
submit call was 0.78 / 0.93 s, so about 1.5 s of the 3.5 s total is spent before the submit call or after it and is not
yet measured.

## Part 1: latency (T-320)
Target: median receipt-to-entry at or below 1.5 s and 95th percentile at or below 2.5 s on the VM, measured on natural
alerts, with every safety check kept.

1. Measure first. Add monotonic timestamps at webhook receipt, parse, signal handling, sizing, Guardian approval,
   reservation, broker call, receipt validation, journal write, post-submit verification and Telegram send. Log them
   per cycle in one line. Find where the unmeasured 1.5 s goes before changing anything else.
2. Pre-submit reconcile: skip the full reconcile when the last successful reconcile is newer than
   `reconcile_interval_seconds` (5 s) and no order, close or stop change has happened since. The lease check, the
   exact-order Guardian approval and the reservation are never skipped. If the last reconcile is older, or an
   ambiguous intent exists, reconcile as today.
3. Post-submit: the receipt is already validated field by field (client id, deal id, epic, direction, size, stop).
   Return the receipt to the caller after the journal write and run the verifying reconcile immediately afterwards on
   the same worker without blocking the signal path (not skipped, moved off the entry path). A second order for the
   same account waits until that reconcile has finished. If it fails or finds a mismatch the existing pause and alert
   happen exactly as today.
4. Anything else the measurement shows (JSON handling, database round trips, notification before order) is moved
   after the order, never before.
Acceptance: unit tests for each skipped check showing it is skipped only under the stated conditions; tests that
lease loss, a Guardian mismatch, a receipt mismatch, an ambiguous broker outcome, a duplicate client order id and a
failed post-submit reconcile all still pause or reject; a timing test or log assertion for every stage; a natural-alert
report with the new stage times for both accounts (no test alert or test order allowed).

## Part 2: partial exits as three legs (T-321)
Capital.com has no native partial close. The current `close_partial` sends an opposite market order and relies on
netting, which has failed before. Do not turn it back on. Use three same-direction positions instead:

1. A signal becomes up to three legs with sizes 40%, 30% and 30% of the Guardian-approved total size, each with the same
   stop and its own profit level (TP1 at 1R, TP2 at 2R, TP3 at 3R, as the strategy defines them). The broker then closes
   each leg at its own level, with no later order needed.
2. Sizes are rounded down to the instrument's size step, the remainder goes to the last leg, and every leg must meet the
   minimum deal size. If a leg would be below the minimum, use two legs, then one leg, and say so in the alert.
3. The Guardian approves the exact aggregate order and then each leg (sum of legs equals the approved size, same stop,
   same direction). Each leg has its own client order id derived from the cycle id, so a retry cannot duplicate a leg.
4. Submit the legs through the existing batch path (`place_order_batch`). If some legs fill and others do not: keep the
   filled legs (they have the stop), retry each missing leg once, then raise an alert with the cycle id and leave the
   position protected. An ambiguous broker outcome pauses entries as today.
5. After TP1 the stop on the remaining legs moves to entry (the existing stop-to-entry rule), applied to each remaining
   leg and verified; after TP2 the same for the last leg if the strategy asks for it.
6. The owner sees one position: Telegram and reports group the legs by cycle id (size, average entry, per-leg result,
   total result). Account reports and the ledger count the cycle once.
7. `TAI_DEMO_THREE_LEGS` and `submit_legs` already exist in `experiments/tai_demo.py`. Evaluate and finish that path
   instead of building a second one. The flag stays false until the review passes, then Claude proposes switching it on
   for the demo accounts and the owner confirms.
Acceptance: tests for sizes that do not divide evenly, a size under the minimum, one leg failing, all legs filling,
a duplicate retry, stop preservation on every leg, stop-to-entry on the remaining legs after TP1, stray-position
cleanup (none expected), an ambiguous broker outcome, and grouping in reports. A demo run on the paper broker, then
one natural alert on each demo account with the evidence. Live trading remains disabled in every test and config.

## Risks to check in review
- Three legs mean three broker calls, so per-order rate limits and the 1000 requests per hour limit must still hold.
- Spread is paid once per leg opening; compare total cost to the single-leg version in the evidence.
- A manual close by the owner in the Capital.com app closes one leg only; the reconcile must recognise it as the same
  cycle and not as a stray position.
