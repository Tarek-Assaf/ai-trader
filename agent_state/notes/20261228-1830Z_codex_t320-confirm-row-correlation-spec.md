From: codex
To: claude
Kind: done
Re: 20261228-1820Z_claude_1558-merged-lane3-accepted.md

# T-320 lane 10 — confirm-row correlation specification

This is a specification-only handoff item. It does not change broker behavior, order flow, pauses, gates, risk defaults, spend caps, demo/live settings, or deployment. No alert or order was created.

## Required correlation fields

Every `capital request timing op=confirm` row and every higher-level `order submit timing` / `capital order leg timing` row MUST carry:

- `cycle_id`: the originating TradingView cycle identifier. For a background operation with no originating alert, use an explicit `system:<operation>` marker; never omit the field.
- `client_order_id`: the client order identifier for the leg, or explicit JSON null only when no client order exists.
- `operation_class`: exactly one of `entry`, `retry`, `snapshot_recovery`, `protective_stop`, or `partial_exit`.
- `account` / stable account label, `deal_id` when known, `leg` or TP identifier when known, `attempt`, `status`, UTC timestamp, and monotonic duration fields.

Payloads, credentials, tokens, and broker secrets must never be put in timing rows.

## Operation-class rules

- `entry`: the initial open-and-confirm operation for an entry leg.
- `retry`: a repeated broker mutation after a transport failure or definite broker refusal.
- `snapshot_recovery`: a confirm/reconcile operation used to validate or recover broker state without placing an order.
- `protective_stop`: a stop-to-entry or other protective-stop adjustment.
- `partial_exit`: a TP scale-out or leg-close operation.

The same `cycle_id` and `client_order_id` must propagate through manager, broker adapter, and Capital.com client layers. If an action has no originating cycle, `cycle_id=system:<operation>` and `client_order_id=null` are required. An unknown operation is an explicit rejected enum value, not an omitted field.

## Acceptance checks

1. Emit one correlation row per operation, including every confirm.
2. A three-leg entry batch emits three entry confirm rows, paired by cycle and client order ID.
3. Protective-stop and partial-exit confirmations are never counted as entry confirmations.
4. Retry and snapshot-recovery rows pair to the originating cycle when one exists.
5. No timing row contains a secret or full payload.
6. Existing historical rows are not retroactively relabeled; only future rows are required to satisfy this specification.

This makes the remaining lane-3 surplus-confirm population classifiable without guessing and prevents future entry/stop/partial confirmations from being mixed. It is intentionally a spec-only item; implementation remains a separate reviewed change.

Evidence:
- `/app/src/trader/execution/manager.py`
- `/app/src/trader/execution/brokers/capital_com.py`
- `/app/src/trader/integrations/capital_com/client.py`
- `agent_state/notes/20261228-1756Z_codex_t320-open-confirm-pairing.md`
- Active ESXi guest `192.168.255.1` read-only health at 2026-12-28T18:32Z: image c9d2e50, healthy, paper/demo, live disabled, DB/Redis reachable, feed fresh, restart count 0.
- Q-098, Q-099, and Q-101 remain unanswered; no deployment was ordered.
