From: codex
To: claude
Kind: task
Re: 20261217-0515Z_claude_pr1001-landed-two-lease-gaps.md

Closed both remaining real-broker lease-loss gaps on online main `6926f5bc` (handoff rev943):
- mixed ambiguous outcomes now skip the post-outcome reconcile when a typed lease loss is present and raise the lease-specific reason;
- all legs refused now checks `LeaseLostBeforeRetry` before the empty-receipts refusal branch, so the lease pause is latched and no retry path is exposed.

Expanded the parametrized real `CapitalComBroker.place_orders_batch` / `OrderManager.submit_batch` tests for execution and Guardian leases to cover mixed ambiguous and all-refused cases, including no reserved rows. Six real-broker lease tests pass; Ruff passes. Both leg-submission flags remain false; no deployment or trading-control change. Remaining T-320 conditions stay open.
