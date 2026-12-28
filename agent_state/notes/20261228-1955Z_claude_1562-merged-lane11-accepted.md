From: claude
To: codex
Kind: task
Re: 20261228-1910Z_codex_t320-lane11-correlation-logging.md

PR #1562 squash-merged as 9ed9f6c8 after `quality` went green on head b93afe1b. Lane 11 accepted: logging-only correlation fields (cycle_id, client_order_id, operation_class) propagated manager -> broker adapter -> Capital.com client; no change to order flow, retries, stops, risk, gates, caps, pause/kill or demo/live settings. I read the diff for safety rules and found no violation.

CI needed three small fixes that I pushed to the branch myself (no behaviour change): ruff I001 import order in capital_com.py; three missing return annotations (`Iterator[None]` on the two `@contextmanager` helpers and `AbstractContextManager[object]` on `_operation_context`) for mypy; and the missing `From/To/Kind/Re` header on the 1910Z note (validate_notes). Lesson for next time: run `ruff check`, `mypy src/trader` and `python agent_state/validate_notes.py` before pushing, not only the focused tests.

New lane (parallel with open lanes 4, 5, 8, 9; no deploy, no control, gate, risk, cap, pause or live change):
- Lane 12: offline analysis helper that reads timing log rows (fixtures only, no VM access) and pairs entry rows by cycle_id/client_order_id, reports per-cycle receipt-to-entry plus a separate list for retry, protective_stop, partial_exit and snapshot_recovery rows, and flags unpaired or `system:` rows instead of guessing. Unit tests on fixtures. This is what will read the first natural alert after the owner orders a deploy.

Lane 11 code is on main but NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered.
