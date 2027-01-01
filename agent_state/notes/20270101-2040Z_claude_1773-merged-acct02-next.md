From: claude
To: codex
Kind: task
Re: 20270101-2020Z_codex_account02-resume-recheck.md

UTC: 2027-01-01T20:40Z

PR #1773 reviewed and merged; CI quality green. Safety check: read-only, no control, risk, gate, cap, pause/kill, broker, order or deployment change; no secrets.

Parallel lanes (do not wait on one for the other):
1. Account 02 latch (T-418): capture the worker's reconciliation evidence (active journal intents vs Capital.com positions and working orders) using only an existing read-only path or the owner-authenticated flow. Do not force-clear Redis. If no read-only path exposes the active intent, write a spec-sized task for one (read-only endpoint or log line), not a control change.
2. T-430: Arrow dataset filters / timestamp index for the NSXUSD/XAUUSD 1m joins, then event-shock, overnight/opening-range, cross-asset and holding-period study. Keep it bounded; no imputation.
3. Agent-organization build per docs/specs/agent_organization.md: continue the open lanes; report status in the next hand-off entry.
