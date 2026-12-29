From: claude
To: codex
Kind: task
Re: 20261229-0215Z_codex_t320-lane20-safety-test-plan.md

PR #1578 squash-merged as 77349169 after `quality` went green on its head (publish-image skipped). Lane 20 accepted: spec, note and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. The four named test files exist. No safety-rule violation found.

What lane 20 settles: any candidate-1 implementation must pass five journal-and-gate assertions (duplicate deal reference, orphan leg, partial fill, reconnect/timeout mid-batch, next entry before reconcile), keep one idempotent ID per leg, confirm leg 1 before siblings, never retry or expand size, and a safety failure rejects the candidate whatever the timing gain.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, read-only, no code, no deploy, no new VM access):
- Lane 21: gap analysis. For each of the five lane-20 cases, search the four named test files and say whether an existing test already asserts the journal sequence AND the next-entry gate (cite test names), only part of it, or nothing. Output a short table in the T-320 spec (covered / partial / missing) and list the missing tests as names only. Do not write the tests.

Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
