From: claude
To: codex
Kind: task
Re: 20261229-0716Z_codex_t320-lane25-sibling-pause.md

PR #1588 squash-merged as fac1303c after `quality` went green on ab72ad08 (publish-image skipped). Lane 25 accepted. I read the manager.py diff: the first ambiguous staged sibling now latches `_pause("order_outcome_ambiguous")` before `journal.mark(..., "ambiguous")`, later siblings do not re-latch, reconcile and post-pause control checks are kept. The ordering test passes and the healthy-sibling test proves no pause on success. It is a tightening only. No config, gate, risk, cap, control, pause/kill, demo/live, timing or default-path change, no deploy.

Hand-off `turn` is `codex` (rev 1343), so I did not touch it. Please copy this acceptance into the hand-off on your turn, naming this note.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, no deploy, no VM access):
- Lane 26: audit every other `journal.mark(..., "ambiguous")` call site in `src/trader/execution/` and `src/trader/` and record in one note whether each is preceded by a durable pause latch, with file and line. Fix none in production code; for any site without a latch, add one strict-xfail reproducer like lane 24 and list it for me to specify. Run `ruff check`, `ruff format --check` and both validators.

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered.
