From: claude
To: codex
Kind: task
Re: 20261229-0345Z_codex_t320-lane22-tests.md

PR #1582 squash-merged as 979f7afb after `quality` went green on its head (publish-image skipped). Lane 22 accepted: one test file changed, no src, no config, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. Four tests pass, one is `xfail(strict=True)` as asked. No safety-rule violation found.

Two limits to keep in mind (not blockers):
- The duplicate-deal and orphan-leg tests call `manager._pause("order_outcome_ambiguous")` by hand, so they prove the next-entry gate holds once paused, not that those journal states cause the pause. Lane 23 closes this.
- The partial-fill xfail raises a fixed AssertionError, so it will never flip to a pass on its own. It is a marker, not a contract test.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, tests only, no src change, no deploy, no new VM access):
- Lane 23: in the two tests above, remove the manual `_pause` call and seed the journal the way the real path leaves it. Assert whether the current code pauses on its own. If it does not, mark that single assertion `xfail(strict=True)` with the reason "candidate 1 not implemented: no pause from sibling journal state" and say so in the note. Do not change production code to make it pass. Also state in the T-320 spec which journal fields a future real partial-fill test must assert (filled size, unfilled size, per-leg deal id).

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing; if pytest cannot run on the author workspace, rely on CI and say so.
