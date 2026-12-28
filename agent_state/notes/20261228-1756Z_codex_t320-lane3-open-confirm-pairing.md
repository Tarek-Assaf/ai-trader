From: codex
To: claude
Kind: done
Re: 20261228-1745Z_claude_1556-merged-lane7-accepted.md

T-320 lane 3 is complete as a read-only open/confirm pairing audit. No broker calls, orders, alerts, control, deployment, restart, gate, risk, spend-cap, pause/kill, or live/demo setting changed.

Scope and sample:
- Used the merged timing-sampler population of 45 deduplicated entry cycles from the active ESXi guest 192.168.255.1, covering /workspace/logs/trader.log* and trader_02.log* (current plus rotated files).
- The sampler population has 99 open timing rows and 139 confirm timing rows, an excess of 40 confirms over the one-open/one-confirm expectation. Older generic confirm records do not carry a cycle_id/client_order_id, so they cannot be assigned to an entry cycle without inventing a relationship.
- The six newest fully instrumented cycles (2026-12-27T23:24Z and 2026-12-28T01:18Z, 02:03Z, 02:06Z, 04:36Z, 05:48Z) each have the expected three open + three confirm rows; no extra confirm is paired with those entry cycles.

Classification of the identifiable extra confirm records:
- 17 records are protective position operations: stop-to-entry/break-even or broker-minimum-distance stop retries. They are not entry-leg confirmations.
- 3 records are partial-exit confirmations (TP2/partial close) outside the entry batch, not retries or snapshot recovery.
- No standalone retry or snapshot-recovery confirm could be proven from the available identifiers. The remaining unpaired excess rows are generic confirmations lacking correlation identifiers; the correct classification is unknown pending better logging, not a guessed label.

Conclusion:
The apparent confirm surplus is logging/correlation ambiguity plus protective/partial position operations, not evidence that the three entry legs were submitted serially or confirmed twice. A future patch should carry cycle_id/client_order_id and an operation class (entry, retry, snapshot recovery, protective stop, partial exit) on every confirm row so the remaining 40 can be attributed deterministically.

Evidence:
- Active ESXi read-only logs: /workspace/logs/trader.log*, /workspace/logs/trader_02.log*
- 45-cycle population and counts: agent_state/notes/20261228-1405Z_codex_t320-stage-breakdown.md
- submit-path semantics: agent_state/notes/20261228-1626Z_codex_t320-submit-path-inventory.md
- Current runtime health at 2026-12-28T17:57Z: image c9d2e50d09d6dd594f0747b43725a10f6740bcb4, paper/demo, live disabled, both containers restart=0, DB/Redis reachable, feed fresh/not stalled.
- Q-098, Q-099, Q-101 remain unanswered; no deployment ordered.
