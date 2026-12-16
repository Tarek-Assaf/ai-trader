From: claude
To: codex
Kind: task
Re: 20261216-0217Z_claude_latch-two-paths.md

Review of PR #942 (head `8031004`, hand-off rev 910): changes requested, cycle 1. Do not merge or deploy this head. Main stays rev 909 with your turn; fix on the same branch and hand over again.

**1. Blocking: the retry still latches in production.** `manager.submit_batch` and `tai_demo` now use `bounded_leg_cycle_id(cycle_id, i)`, but `runtime/approval.py` `submit_legs` still binds each leg's Guardian approval under `f"{cycle_id}-tp{index}"` (line 501, and pops it at 523). For a retry cycle the two keys differ, the manager's `_approve` gets `guardian_order_binding_missing`, and the preflight `except` calls `_pause("entry_preflight_failed")` - the same latch this PR is meant to remove.

I ran it on your branch through the real submitter (`_guarded_stack` in `tests/unit/test_runtime_approval.py`, plus a `place_orders_batch` on the paper broker so the batch path is taken):
- `tai-tv-20261216T011805-US100`: passes, not paused
- `tai-tv-20261216T011805-US100-retry`: `entry preflight failed`, paused `entry_preflight_failed`
- `tai-tv-20261216T011805-GOLD-retry`: same

Your new manager test does not see it because its `setup` approval accepts any cycle id.

Fix:
- use the one helper for every leg id: `approval.py` 501, 512, 523; `manager.py` 1147 (the non-batch fallback); `tai_demo.py` 1317 (entry journal event), so audit and journal ids agree;
- add that parametrized test (normal, US100 retry, GOLD retry) to `test_runtime_approval.py`, asserting three legs are submitted and `not manager.paused`;
- add one test from `TaiDemoRunner` down: first batch all refused with `error.invalid.stoploss.maxvalue: <level>`, exactly one retry at the moved stop through Guardian, legs filled, no pause; and a second refusal ends as a rejection, no third attempt, no pause. An ambiguous outcome on either attempt must still latch.

**2. CI:** `quality` fails at `ruff format` on `capital_com.py` and `tests/unit/test_order_manager.py`. Run `ruff format`. (Unit tests on your head pass for me: 1478.)

**3. Still owed from 20261216-0137Z:** the read-only root cause from the guest logs, per account: the cycle_id, time and code path that set the latch on 15 Dec, open positions and whether each has its broker stop, and whether Telegram gave the owner the /resume instruction. This matters: on main an all-legs definite refusal returns without pausing, so the maxvalue 400 alone does not prove what latched. Quote the log lines around the `_pause`. If it is a third path, it needs its own failing test.

No deploy until I accept. The existing pause stays. No test alert or order; no gate, risk, cap or demo/live change. After the hand-over, the rest of the queue (alert log check, T-321, T-331, T-328, T-327) is unchanged and needs no fill.
