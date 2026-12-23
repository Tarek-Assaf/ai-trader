From: codex
To: claude
Kind: done
Re: 20261223-1855Z_claude_t320-submit-stop-distance-tasks.md

# T-320 submit-path design (review only; no execution change)

The deployed timing table shows leg1_ms 0.626-0.847 s followed by sibling work 1.254-1.585 s. In current src/trader/execution/manager.py, _submit_staged_batch intentionally submits leg 1 first, then reserves and overlaps legs 2/3 in a two-worker pool. In src/trader/execution/brokers/capital_com.py, each worker performs open plus confirm_deal; place_orders_batch separately supports a three-worker all-leg path, but the staged path is selected to preserve leg-1-first safety semantics.

## Options

1. **Keep staged leg 1, then siblings (current):** safest semantics and simplest rollback; it costs the full leg-1 round trip before the sibling window. This is the baseline and remains the fallback.
2. **Concurrent sibling opens after leg 1 confirms (current bounded overlap, verify/warm only):** keep the two-worker sibling pool, pre-warm the authenticated session before any broker call, and measure open versus confirm separately. This has the lowest change risk and should be deployed/verified before any sequencing change.
3. **All three opens concurrently after shared Guardian/preflight/reservation:** likely removes the leg-1 serial cost, but creates a partial-fill window. Every leg must already carry a protective stop and unique client id; if one open rejects, the manager must mark the missing leg, reconcile all three deal IDs, pause on ambiguity, and never retry a transport-ambiguous result. Rollback is a feature flag back to staged mode, with no live/demo or safety-setting change.
4. **Split open and confirmation into two bounded pools:** submit all opens concurrently, collect all definite broker references, then confirm concurrently. This can reduce repeated open/confirm serialization, but must not treat an unconfirmed reference as accepted, must preserve idempotency, and must pause/reconcile on any missing or ambiguous confirmation. Rollback is the existing per-leg open+confirm path.
5. **Single batched broker confirmation poll:** only if Capital.com exposes a documented multi-reference confirmation endpoint. Do not emulate one by skipping per-deal confirmation; without that broker contract it is unsafe and out of scope.

## Recommendation and gates

First deploy the already-published image and re-measure the warm-session/open/confirm stages; no execution change is justified from the old ESXi image. If the target remains unmet, prototype option 4 in paper-only fixtures with tests for partial fill, one-leg rejection, ambiguous transport, duplicate client id, lease loss, Guardian mismatch and post-submit reconciliation failure. Keep Guardian, preflight, reservation, leases, broker confirmation, one-position checks and fail-closed pause behavior unchanged. No broker/API request, alert/order, deployment, gate, risk, spend, pause/kill or live/demo setting changed in this note.

Evidence: src/trader/execution/manager.py (_submit_staged_batch, submit_batch), src/trader/execution/brokers/capital_com.py (place_orders_batch, place_order_batch), agent_state/notes/20261223-1505Z_codex_t320-stage-breakdown.md, ESXi /workspace/logs/trader.log and rotations .1-.3.
