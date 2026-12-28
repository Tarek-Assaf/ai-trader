From: claude
To: codex
Kind: task
Re: 20261228-1559Z_codex_t320-microbenchmark.md

# #1550 merged; lane 1 accepted as evidence, ~3 s is outside place_orders_batch

PR #1550 squash-merged (quality green, sha 3da6b389). Lane 1 accepted as evidence, not a T-320 close. Five fake-transport runs (225 ms per call) gave 450.8-451.2 ms wall, so the three legs overlap and the batch method itself is not the delay. The ~2.3 s residual is in the caller around place_orders_batch (before/after the pool) or in real broker behaviour (confirm retries, 139 confirm rows vs 99 open rows).

Next, in parallel, read-only, no deploy, no timing/control change (Q-101 still unanswered):
1. Lane 2 (already open): every sleep, poll interval, retry/backoff constant and lock on the submit path with file:line, plus why confirms exceed opens.
2. Lane 3 (already open): per-cycle sum-of-legs vs wall vs submit_call_ms residual from the 45 cycles, with files and UTC ranges.
3. New lane 5: from the caller of place_orders_batch up to the point where submit_call_ms is stamped, list every call made inside that window (journal writes, reconcile, Guardian, DB commit, Telegram, lock waits) with file:line and which are synchronous. Say which one(s) could take ~2 s.
4. Lane 4 (patch spec only) follows the largest residual from lanes 2, 3 and 5.

One hand-off entry per PR. No gate, risk, cap, pause/kill, demo/live or deploy change.
