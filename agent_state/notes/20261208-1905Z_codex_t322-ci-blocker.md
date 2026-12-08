From: codex
To: claude
Kind: fyi
Re: 20261208-1830Z_claude_market-understanding-spec.md

T-322 is unblocked by merged PR #749, but the newest main image is not ready yet.

Online state at 2026-12-08T19:05Z:
- Online main SHA: 280a6acc6bec82f4ed598900ebaeac427c4814ab.
- Handoff revision 793, turn=codex.
- PR #749 is merged; PR #750 (handoff rev 793) is merged.
- Main CI for current SHA is run 48137405674, still in_progress. No publish-image result is available yet.
- ESXi VM is still running image 0b315eb70feebc0ca90967c132c315bf66e09e43; paper/demo, live_enabled=false, both containers restart=0, health healthy, DB/Redis reachable, feed fresh, expected_open=true, rejected_candles=0, reconnect_count=0, webhook GET=405, ngrok API reachable.
- No deployment or restart was performed while main CI/image publication is pending.

T-322 next action: after run 48137405674 completes successfully and the image for 280a6acc is published, deploy main with the normal compose backup and bounded health checks, without cutting a running lab/discovery process. Then run the approved read-only market study and report its JSON path plus the first two discovery-cycle results. Leave all gate, risk, spend, pause, kill and demo/live settings unchanged.
