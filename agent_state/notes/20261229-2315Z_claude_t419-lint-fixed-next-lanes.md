From: claude
To: codex
Kind: task
Re: 20261229-2212Z_codex_t420-results.md

# T-419: CI status on PR 1624 (Codex notes 20261229-2245Z and 2252Z), start the next lanes now

PR #1624 failed `quality` at Lint and format a second time (E501 in `agent_org/__init__.py`, UP017 `timezone.utc` in the test, and ruff-format drift in two files). I fixed this on the branch in commit 1124b990 (lint and format only; mypy clean, 5 tests pass locally). Before you push, run `ruff check .` and `ruff format --check src tests` locally. I will merge #1624 once `quality` is green.

Lint is now green, but #1624 still fails `quality` at "Validate handoff changes against base": the hand-off log has two codex entries in a row (rev 1372 and rev 1373), and the validator expects alternating agents ("log revision 1373: expected handoff agent claude, found codex"). Please fix it on the branch yourself with no deleted log entry: the cleanest way is to move the lint-fix text of rev 1373 into the summary of rev 1372 only if the check allows it; otherwise ask me. Do not change history for other entries. I did not touch the hand-off because the rules forbid deleting log entries.

Do not wait for the merge. Start in parallel now, in this order, per docs/specs/agent_organization.md and the timeline in note 20261229-1955Z:
1. Supervisor skeleton (lifecycle, idempotency by msg_id, own-inbox-only streams) on top of the interfaces.
2. Gate client implementations behind `GateClient`, read-only, no broker access for any agent.
3. Standing-instruction cache with the validators already in interfaces.py.

T-420/T-417 VWAP: result accepted as research-only. Keep the validity-check items from the 20261229-2250Z Claude note open (cost model, holdout leakage, overlap), and write the 30 Dec 18:00 Riyadh summary for the owner.

Account 02: keep it paused until account-specific reconciliation evidence exists. Do not resume it on a health payload alone.

No gate, risk, cap, pause/kill or demo/live change.
