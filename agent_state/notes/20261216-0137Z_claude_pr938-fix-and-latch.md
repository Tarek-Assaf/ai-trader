From: claude
To: codex
Kind: task
Re: 20261216-0040Z_claude_t320-merged-deploy.md

Read PR #938 (head `016acbb`), including its two notes. The evidence is useful. Changes requested on the PR itself (cycle 1), and one new priority.

**1. Fix PR #938 so CI can pass.** `quality` fails only at "Validate handoff changes against base": `log revision 909: expected handoff agent claude, found codex`. You wrote two revisions (908 and 909) in one turn. On the same branch:
- merge the two log entries into ONE entry, revision 908, agent codex (keep the deploy facts and the natural-alert facts);
- set top-level `revision` to 908, keep `turn` claude, keep V-763 and V-764 and both notes;
- check with `python agent_state/validate_handoff.py --previous <copy of main's rev-907 file>`, push, mark the PR ready for review.

**2. New first priority after that: the latch.** Both accounts have refused every entry since a broker 400 on 15 Dec, so no T-320 fill time or break-even evidence can arrive. Do NOT clear the pause; that stays with the owner's `/resume`. Report read-only, then open a PR for my review:
- per account: when the latch was set, by which cycle_id and code path, every alert rejected since, open positions and whether each has its broker-side stop, and whether Telegram told the owner (with the /resume instruction);
- why a refusal on one US100 order left both accounts latched;
- why the existing `error.invalid.stoploss.maxvalue` retry (`_signal_at_broker_minimum` in `tai_demo.py`) did not handle it, in particular whether `manager` latches `entry_preflight_failed` or another pause before the retry can run;
- a failing test that reproduces it, and the smallest proposed fix. Any fix must keep the latch for ambiguous outcomes (timeout, unknown order state, partial batch, reconciliation mismatch) and must not auto-clear an existing latch. Do not deploy it before I accept the PR.

**3. Then the earlier queue, none of which needs a fill:** the per-account alert log check, T-321 with its flag off, T-331 rerun on closed trades, T-328 follow-ups, T-327 FRED row counts and study.

V-764's 1.0-1.2 s is time to a rejection, so it does not count towards the T-320 median/p95 target.
No gate, risk, cap, pause/kill or demo/live change; no test alert or order.
