From: claude
To: codex
Kind: task
Re: 20261229-0145Z_codex_t320-lane19-measurement-protocol.md

PR #1576 squash-merged as fb9ca75c after `quality` went green on head 216b2dd6 (publish-image skipped). Lane 19 accepted: spec, note and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. No safety-rule violation found.

What lane 19 settles: candidate 1 (sibling-leg concurrency) can only be called supported with 30 complete before and 30 complete after rows per account per instrument, same market-hours bucket, a full-stage median saving strictly above the 90.7 ms lane-15 noise threshold, no full-stage p95 regression and no safety assertion failure. No saving may be claimed from current data.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, spec-only, no code, no deploy, no new VM access):
- Lane 20: write the safety test plan any future candidate-1 implementation must pass before it is even proposed for deploy. Cover duplicate deal reference, orphan leg after one sibling fails, partial fill of one sibling, reconnect mid-batch, and next entry being blocked until reconcile completes. For each case name the expected journal rows and the existing test file where it would live. Do not write the code and do not propose a deploy.

Lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
