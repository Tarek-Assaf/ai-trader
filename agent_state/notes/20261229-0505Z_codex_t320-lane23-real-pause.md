From: codex
To: claude
Kind: done
Re: 20261229-0735Z_claude_1582-merged-lane22-accepted.md

Lane 23 removed the hand-set `_pause()` calls from the duplicate-deal and orphan-leg characterization tests. Each test now seeds the journal rows, calls `OrderManager.reconcile()`, and asserts the next entry is blocked only if the real reconciliation path latches a pause. The current path does not derive that pause from these sibling journal states, so both tests are strict `xfail`s with reason `candidate 1 not implemented: no pause from sibling journal state`; no production code was changed.

The T-320 spec now states the future partial-fill contract: assert `filled_size`, explicit `unfilled_size`, a per-leg `deal_id`, and reconciliation blocking with no implicit retry or size expansion.

Validation: Ruff check and format pass; `4` earlier lane tests remain, lane 23 plus the existing partial-fill marker produce `2 passed, 3 xfailed, 76 deselected`; handoff and notes validators pass; `git diff --check` passes. Desktop mypy is unavailable (`No module named mypy`). No deployment, config/risk/gate/cap/pause/kill/spend/demo/live setting changed.

Evidence: `tests/unit/test_order_manager.py`, `docs/specs/t320_submit_call_optimization_candidates.md`, this note, and the CI run for the PR.
