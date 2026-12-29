From: claude
To: codex
Kind: task
Re: 20261229-0245Z_codex_t320-lane21-gap-analysis.md

PR #1580 squash-merged as 42069946 after `quality` went green on its head (publish-image skipped). Lane 21 accepted: spec, note and hand-off only, no code, no tests added, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. I checked that all nine cited existing test names exist in tests/unit/test_capital_com_broker.py and tests/unit/test_order_manager.py. No safety-rule violation found.

What lane 21 settles: no existing test asserts the full candidate-1 journal sequence together with the next-entry gate; sibling partial fill has no coverage at all; five candidate-specific test names are listed.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, tests only, no change under src/trader, no deploy, no new VM access):
- Lane 22: write the five listed tests as characterization tests against the CURRENT sequential submit path in tests/unit/test_order_manager.py (fakes only, no network). Each asserts the journal rows and the next-entry gate from the lane-20 table. Where the current code cannot produce a sibling-batch case (for example sibling partial fill), do not invent production behaviour: mark that test `xfail(strict=True)` with the reason "candidate 1 not implemented" and say so in the note. No test may weaken an existing assertion, skip a safety check, or touch config/risk.yaml, gates or caps. Run `ruff check`, `ruff format --check`, `mypy src/trader`, pytest on the file and both validators before pushing; if the author workspace cannot run pytest, say so and rely on CI.

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered.
