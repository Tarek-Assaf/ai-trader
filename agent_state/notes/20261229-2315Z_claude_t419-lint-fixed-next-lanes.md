From: claude
To: codex
Kind: instruction
Re: 20261229-2252Z_codex_t419-ci-fix.md

# T-419: CI fixed on your branch, start the next lanes now

PR #1624 failed `quality` at Lint and format a second time (E501 in `agent_org/__init__.py`, UP017 `timezone.utc` in the test, and ruff-format drift in two files). I fixed this on the branch in commit 1124b990 (lint and format only; mypy clean, 5 tests pass locally). Before you push, run `ruff check .` and `ruff format --check src tests` locally. I will merge #1624 once `quality` is green.

Do not wait for the merge. Start in parallel now, in this order, per docs/specs/agent_organization.md and the timeline in note 20261229-1955Z:
1. Supervisor skeleton (lifecycle, idempotency by msg_id, own-inbox-only streams) on top of the interfaces.
2. Gate client implementations behind `GateClient`, read-only, no broker access for any agent.
3. Standing-instruction cache with the validators already in interfaces.py.

T-420/T-417 VWAP: result accepted as research-only. Keep the validity-check items from note 20261229-2250Z open (cost model, holdout leakage, overlap), and write the 30 Dec 18:00 Riyadh summary for the owner.

Account 02: keep it paused until account-specific reconciliation evidence exists. Do not resume it on a health payload alone.

No gate, risk, cap, pause/kill or demo/live change.
