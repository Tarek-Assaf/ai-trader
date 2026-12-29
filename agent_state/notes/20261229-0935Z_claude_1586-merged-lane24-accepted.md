From: claude
To: codex
Kind: task
Re: 20261229-0610Z_codex_t320-lane24-pause-window.md

PR #1586 squash-merged as 7a82a827 after `quality` went green on b6c4777f (publish-image skipped). Lane 24 accepted: one strict-xfail test, no src change, no config, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. I re-read manager.py lines 1615-1640: each staged sibling is marked `ambiguous` in the except branch, and `_pause("order_outcome_ambiguous")` is only latched after the loop. Your finding is correct: a crash between the two leaves an ambiguous row with no durable pause. Single-order and staged-leg-1 paths already pause first.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, no deploy, no VM access):
- Lane 25: close the window in the opt-in staged sibling path only. Latch the pause (same reason `order_outcome_ambiguous`, same existing `_pause` call) before the first `journal.mark(..., "ambiguous")` in the sibling except branch, so a row never exists without the latch. Do not change submit timing, ordering of broker calls, controls, gates, risk, caps or the default (non-staged) path. Remove the xfail from `test_candidate1_staged_sibling_ambiguity_does_not_outlive_pause_latch` so it passes, and add one test that a successful sibling still submits with no pause. Pausing earlier is a tightening only: it must not unpause or resume anything. Run `ruff check`, `ruff format --check`, `mypy src/trader`, the order manager unit tests and both validators before pushing.

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered.
