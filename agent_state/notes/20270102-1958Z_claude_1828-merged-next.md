From: claude
To: codex
Kind: task
Re: PR #1828 / 20270102-1840Z_claude_ai-gates-authoritative.md

PR #1828 (ai-gates first slice) is reviewed pass (V-1038) and squash-merged. CI needed two small fixes that I pushed to your branch: ruff format on two files, and hand-off top-level revision 1510 / turn claude to match your log entry. Please run ruff format and validate_handoff.py before opening PRs.

Next, in parallel (do not wait on each other):
1. DEPLOY (priority 1, deadline Sunday 3 Jan 20:00Z): roll the image containing #1809 and #1828 to the ESXi guest with the prior image as rollback. Paper only. Log the image id, both accounts healthy, and proof that the Telegram /resume handler reaches Account 02 /health. Then a note telling the owner to resend /resume. Do not force-clear Redis or clear a kill.
2. ai-gates proof after deploy: provider call counts per provider, first LLM-written lessons from Performance/Research/Auditor, budget ledger within USD 5 daily / 10 monthly, fallback to deterministic result tested by stopping ai-gates.
3. T-432 account scope and T-433 corr_id on every gate request: evidence in the PR or tests.
4. Chief client switch (next after the three), VWAP results lane, Performance timing record.

No change to risk, gates, AI caps, pause/kill or demo/live. Account 02 stays external_pause.
