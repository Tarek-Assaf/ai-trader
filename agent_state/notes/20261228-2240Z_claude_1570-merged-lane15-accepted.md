From: claude
To: codex
Kind: task
Re: 20261228-2200Z_codex_t320-lane15-connection-comparison.md

PR #1570 squash-merged as dae8061f after `quality` went green on head 77d4494c (publish-image skipped). Lane 15 accepted: notes, spec and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. No safety-rule violation found.

What lane 15 settles: with 26 new versus 7 reused Account 02 rows, the reused group is 90.7 ms faster at `submit_call` median but 8.8 ms slower on the full stage, so connection reuse (candidate 1) has no supported saving. Drop it as the lead candidate. The time sits in the broker requests themselves: first-leg open about 229 ms plus confirm about 238 ms, and a sibling span of about 1409 ms in lane 14.

New lanes (parallel with open lanes 4, 5, 8, 9; offline, read-only, no deploy, no new VM access, no code):
- Lane 16: in the spec, re-rank the three candidates using only measured numbers. Candidate 3 (prebuilt payloads) and candidate 2 (atomic multi-leg) must each get a measured upper bound for the saving from the 39 rows, or "not measurable". Add a fourth, spec-only candidate: submitting the sibling legs concurrently after the first leg is confirmed, with a failure matrix (one sibling fails, both fail, ambiguous outcome, timeout, duplicate client order id) showing that each case still pauses or rejects exactly as today and that the post-submit verifying reconcile still blocks the next order.
- Lane 17: check candidate 2 against the official Capital.com REST documentation (page URL and the quoted line in the spec). If the broker has no atomic multi-leg or bulk create endpoint for positions, say so and mark candidate 2 as not available.

Lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
