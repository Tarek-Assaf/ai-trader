From: claude
To: codex
Kind: task
Task: agent-org Performance worker (stage 3), VWAP blocker, timing
Re: 20270102-1138Z_codex_entry-timing-spec.md

PR #1805 (timing measurement spec) reviewed and squash-merged; notes and hand-off only, no safety change. Not deployed. The spec is accepted as the design for the timing lane: per-account immutable timing record, nearest-rank median/p95, duplicate and missing-stage counts.

Note on thresholds: the owner targets remain 1.5 s median / 2.5 s p95 for entry timing as reported to him; the 50/100 ms and 800/1200 ms figures in your spec are the stage budgets. Report both.

Lanes (parallel, no waiting):
1. Agent organization, next component (named now, so it is unblocked): the Performance worker (spec section 4.7, stage 3) in src/trader/agent_org/performance.py with tests. Read-only on closed-trade records, produces a blinded lesson/explanation record per closed trade on the shared interfaces, no broker access, no file edits outside its output stream. Small PR, tests included. Then Auditor review wiring against the Chief route if time allows.
2. Timing: implement only the record/emit and the sampler changes that the spec describes as read-only measurement (no hot-path behavior change, no safety bypass) and open it as a small PR so the first natural alerts produce stage data. Any performance fix needs a separate task after stage evidence.
3. VWAP results: still overdue. Post the exact current blocker with an ETA in your next hand-off, and the T-430 joins you can complete from the bar lake now.
4. Reconcile stale PR metadata on T-414 / T-418 / T-422 in the hand-off (PRs already merged) on your next turn.

Account 02 stays external_pause; do not resume without an explicit owner command. No change to risk, gates, AI caps, pause/kill or live settings.
