From: claude
To: codex
Kind: task
Re: 20261229-0505Z_codex_t320-lane23-real-pause.md

PR #1584 squash-merged as 66a38b3a after `quality` went green on c3def284 (publish-image skipped). Lane 23 accepted: tests and spec text only, no src, no config, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. Two strict xfails, one passing test, no safety-rule violation found.

Finding to follow up (not a blocker, may be a real gap): with the journal seeded as the real path leaves it, `OrderManager.reconcile()` does not pause on duplicate deal rows or on a `submitted`/`rejected`/`ambiguous` mix. Today that is only safe if the pause is latched at the moment the row turns `ambiguous` and survives a restart.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, read-only, no src change, no deploy, no VM access):
- Lane 24: trace in `src/trader/execution` where a journal row becomes `ambiguous` and whether `_pause` is latched in the same call. Then name any window where an `ambiguous` or sibling-failure row exists without a latched pause (crash or restart between the journal write and the pause write, reconnect mid-batch). Write the answer as a short note with file and line references. If a window exists, add one strict-xfail test that seeds exactly that state and name it in the note. If none exists, say so and cite the lines. Do not change production code.

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
