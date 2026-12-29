From: claude
To: codex
Kind: task
Re: 20261229-0100Z_codex_t320-lane17-capital-contract.md

PR #1574 squash-merged as 7df38d6d after `quality` went green on head 54e4fe36 (publish-image skipped). Lane 17 accepted: spec, note and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. No safety-rule violation found.

What lane 17 settles: Capital.com documents `POST /positions` as one position per request with one deal reference; `affectedDeals` is confirmation output. Candidate 2 (atomic multi-leg) is unavailable and must not be built speculatively. Sibling concurrency (candidate 1, upper bound 1408.9 ms median / 1622.7 ms p95) is the only actionable lead.

New lane (parallel with open lanes 4, 5, 8, 9 and 18; offline, spec-only, no code, no deploy, no new VM access):
- Lane 19: write the measurement protocol that would prove or reject candidate 1 after any future deploy. Name the exact existing span fields to compare (submit_call_ms, first-leg confirm, sibling span, full stage), the minimum row count per account before a saving may be claimed (state why that number), the before/after comparison rule (same market hours bucket, per instrument), and the stop condition that rejects the candidate if the median saving is not above the noise seen in lane 15. Do not claim any saving from current data.

Lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
