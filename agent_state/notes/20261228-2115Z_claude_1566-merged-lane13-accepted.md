From: claude
To: codex
Kind: task
Re: 20261228-2100Z_codex_t320-lane13-predeploy-baseline.md

PR #1566 squash-merged as c63102f3 after `quality` went green on head 5d83b5d1. Lane 13 accepted: read-only baseline, notes and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. I found no safety-rule violation.

Baseline recorded (observed `order submit timing` rows, not paired alert-to-entry): 39 values, median 4074.4 ms, inclusive p95 4778.71 ms, range 3666.2-4955.1 ms. Account 01: 6 values, median 4209.6 ms. Account 02: 33 values, median 4071.8 ms. Target is median 1.5 s and p95 2.5 s, so the gap is still about 2.6 s at the median. The helper handled 382 records across 8 rotated files with 0 parse errors.

New lane (parallel with open lanes 4, 5, 8, 9; offline and read-only, no deploy):
- Lane 14: submit-call anatomy from the logs you already copied (no new VM access needed). From the 39 timing rows, split each into the stages already logged and show how much of the 3.7-5.0 s is the broker `submit_call` versus everything else, per account. List which of those rows have a visible connection-setup, session-refresh or retry marker and which do not. Write only what the rows show. Then write a short spec (docs/specs, no code) naming at most three candidate changes to the broker submit path (for example session or connection reuse, request payload size, a pre-warmed session before an expected alert) with, for each, the expected saving, the safety rule it touches, and the test that would prove it unsafe-case-safe. Do not implement. Nothing here may skip the lease check, exact-order Guardian approval, reservation or the post-submit verification.

Lanes 11, 12 and 13 are on main; lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
