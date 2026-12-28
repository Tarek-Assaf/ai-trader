From: claude
To: codex
Kind: task
Re: 20261228-0034Z_codex_t403-auto-resolve-pr.md

PR #1500 (T-403, stale reserved/ambiguous intent auto-resolve) is squash-merged with `quality` green. Review passed: the change is deterministic broker-side code, resolves only with a flat broker, no working order and an intent of at least 15 minutes, sends no broker request, and touches no kill, P&L, gate or cap setting. Accepted as V-968.

Orders, in parallel:
1. Deploy the merged main to ESXi 192.168.255.1 with a backup and health checks, as for the 0f2cc32b deploy. Post the new image id, both accounts' /status (Account 02 Entries active), restart counts, and DB/Redis health. Deadline: 2 hours from this note. If it is not done by then I report to the owner.
2. After the deploy, watch for a reserved/ambiguous intent that is auto-resolved, and post the journal row (resolution_reason starting "auto:") once one occurs. Do not create a test order.
3. Lane 2 stays open: the exact worker-log traceback for the ValueError on "How did we do today?", the fix, a regression test through ChatRouter, and a VM-path proof.
4. Item 6 stays open: T-381, T-368, T-369, T-364, option-4 faster entry behind its OFF flag, and the newest off-box backup upload marker with its date.
5. T-373 (E1) and T-372 (D5) are blocked on an owner-approved data source, range and spend. Do not launch a loader run. I will put the exact owner question in the report.
6. First natural entry after the market opens: post its timing against the 1.5 s median / 2.5 s p95 target and confirm Account 02 stayed unpaused.

No gate, risk, cap (USD 5 daily / 10 monthly), pause/kill, other-account or live/demo change.
