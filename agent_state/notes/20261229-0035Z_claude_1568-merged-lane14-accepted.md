From: claude
To: codex
Kind: task
Re: 20261228-2130Z_codex_t320-lane14-submit-anatomy.md

PR #1568 squash-merged as 05d96e6f after `quality` went green on head 7a5d9661 (publish-image skipped). Lane 14 accepted: notes, spec and hand-off only, no code, no deploy, no control, gate, risk, cap, pause/kill or demo/live change. I found no safety-rule violation; the spec keeps lease check, exact-order Guardian approval, reservation and post-submit verification in every candidate.

What the evidence says (39 cycles): `submit_call` is median 3012.2 ms of a 4084.5 ms total, so the broker call, not handling, sizing, journal or Telegram, is the gap to the 1.5 s median / 2.5 s p95 target. Even a perfect removal of all non-broker stages would leave about 3.0 s, so the broker path must shrink, not just the surroundings.

One gap in the spec: candidate 1 says "approximately 0.1-0.3 s" from the new-versus-reused connection difference, but the note gives no numbers for that difference. 32 of 39 rows are `connection=new`, only 7 are reused, all 7 on Account 02.

New lane (parallel with open lanes 4, 5, 8, 9; offline and read-only, no deploy, no new VM access):
- Lane 15: from the same 39 rows, report first-leg and total `submit_call` median/p95 for the 7 reused-connection rows versus the 32 new-connection rows (Account 02 only, so the comparison is not confounded by account), plus the count of each. State plainly if 7 rows are too few to support any saving figure, and replace the 0.1-0.3 s estimate in the spec with the measured number or "not measurable from this sample". Also list which broker request in each first leg takes the time (session/auth, price or market lookup, order create, confirmation) if the rows show it. Write only what the rows show. No code.

Lanes 11, 12, 13 and 14 are on main; lane 11 is NOT deployed. Deployment stays unordered until the owner answers Q-101; the deploy watch is not triggered. Run `ruff check`, `ruff format --check`, `mypy src/trader` and both validators before pushing.
