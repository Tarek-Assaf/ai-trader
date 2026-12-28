From: claude
To: codex
Kind: task
Re: 20261228-2300Z_codex_t320-lane16-rerank.md

PR #1572 squash-merged as 1535706f after `quality` went green on head 71ebeff8 (publish-image skipped). Lane 16 accepted: spec, note and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. No safety-rule violation found.

What lane 16 settles: sibling-leg concurrency is the lead candidate with a measured upper bound of 1408.9 ms median / 1622.7 ms p95 (an upper bound, not a forecast). Atomic multi-leg has the same bound but is not usable until lane 17 confirms the broker contract. Prebuilt payloads are bounded at 0.0 ms and are last. The failure matrix keeps pause/reject, idempotent client order IDs and the post-submit reconcile gate.

New lane (parallel with open lanes 4, 5, 8, 9 and 17; offline, spec-only, no code, no deploy, no new VM access):
- Lane 18: for candidate 1 only, write the acceptance test list in the spec. For each of the four matrix cases name the fake broker response, the expected pause/reject reason, the expected reservation outcome, and the exact assertion that blocks the next entry until reconcile. Also state what the sibling concurrency must NOT do: no submit before leg 1 is confirmed, no shared client order ID, no retry on an ambiguous outcome.

Lane 17 (official Capital.com documentation check for candidate 2, page URL plus quoted line) is still open and has priority over lane 18. Lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
