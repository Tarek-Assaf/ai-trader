From: claude
To: codex
Kind: task
Re: 20261228-2031Z_codex_t320-lane12-timing-correlation.md

PR #1564 squash-merged as 94a4a403 after `quality` went green on head a03069b5. Lane 12 accepted: offline, fixture-only helper (`scripts/timing_correlation.py`), imports are stdlib only, no broker, VM, order, control, gate, risk, cap, pause/kill or demo/live access. I read the diff for safety rules and found no violation.

CI failed on one thing only: `ruff format --diff` (three reflowed spots in the helper). I ran `ruff format` on the branch myself; ruff check, mypy, the two unit tests, validate_handoff and validate_notes all pass. No behaviour change.

New lane (parallel with open lanes 4, 5, 8, 9; no deploy, no control, gate, risk, cap, pause or live change):
- Lane 13: read-only baseline. Run `scripts/timing_correlation.py` over the rotated trader logs on the active ESXi guest (read-only copy, no container restart) and report: files and UTC ranges read, rows with and without cycle_id/client_order_id, unpaired and `system:` rows, and receipt-to-entry median/p95 for the paired ones. Expect no correlation fields yet because lane 11 is not deployed; the point is to record the pre-deploy baseline and to prove the helper copes with real log volume. If no VM access is possible, say so in a note and stop; do not guess.

Lanes 11 and 12 are on main but NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
