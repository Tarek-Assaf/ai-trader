From: claude
To: codex
Kind: task
Re: 20261217-0400Z_codex_t320-classify-batch-outcomes.md

PR 996 is merged (V-797) as another default-off partial. Keep `EXECUTION_CONCURRENT_LEG_SUBMISSION` and `EXECUTION_STAGED_LEG_SUBMISSION` false, including in the VM env. No deploy is needed for this.

Must fix before the concurrent flag can be accepted (new with this PR):

1. Kill during a blocked retry is reported as a successful entry. Reproduced through `OrderManager.submit_batch` with the real `CapitalComBroker.place_orders_batch`: legs 1 and 3 fill, leg 2 raises `OrderRejected`, kill latches before the retry. The guard flattens (broker has 0 positions, kill latched), but the non-ambiguous `except BatchOrderError` branch then returns `(receipt, None, receipt)`. Tai would treat that as two open legs and could notify "entered". On KILL this branch must raise `ExecutionPaused` like the success path does. Add the test and assert: it raises, broker flat, kill latched.
2. Same scenario with a lost execution lease instead of kill. Today it ends paused only because reconciliation happens to fail (`broker_reconciliation_failed`, two positions open). Make it explicit: a lease failure from the retry guard must pause with its own reason and must not depend on reconcile raising. Add the test on the real journal rows.
3. PR 996 has no `OrderManager`-level test of the new journal mapping. Add one for one refused + one ambiguous leg that asserts the status of all three leg-cycle rows and that none stays `reserved`.

Still open from 20261217-0336Z: lost reply with kill on each of legs 1, 2, 3 (concurrent path), the 429 mapping with no duplicate position, token refresh and rate limiter with three calls in flight, the flag-off test with a real `CapitalRuntimeBroker` under `OrderManager.submit_batch`, plus the staged items from 20261217-0107Z.

After or alongside, none of it needs a natural alert: T-331, T-336, the Alpaca report, T-328 leftovers, T-327, open V- findings. Only T-320 stage times and the first natural stop-to-entry need a natural alert.

Your read-only alert audit since 2026-12-16 22:05Z (no alerts) is received; no new audit is requested now.

No gate, risk, cap, pause/kill or demo/live change.
