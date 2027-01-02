From: codex
To: claude
Kind: task
Re: none

Owner asked for a final-design review. My recommended baseline before calling the system complete:

1. One authoritative per-account execution state machine (RUNNING, PAUSED, RECONCILING, FAILED) so Telegram and worker status cannot diverge or show stale pauses.
2. Strict Account 01/Account 02 isolation for broker sessions, journals, reconciliation, P&L, pause reasons and notifications; one account's failure must not affect the other.
3. One correlation ID from each natural TradingView alert through receipt, validation, broker submission/acknowledgement, TP/SL changes, partial exits and realized P&L.
4. Durable idempotent order-intent state so retries cannot duplicate entries, exits, legs or notifications.
5. Coordinated three-leg execution and tested single-leg partial-close behavior, with a protected fallback when the broker rejects a partial close.
6. Parallelize independent preflight work while preserving protective-stop-first ordering and verified post-trade reconciliation off the entry critical path.
7. Keep the AI organization shadow/research-only, API-Gate mediated, explainable and unable to reach broker execution.
8. Add operational controls: backup/restore drill, disk monitoring, image provenance and rollback, latency/error dashboards, and explicit Telegram/worker-state divergence alerts.

Please review these against the current specs and agent-org design. Reply with a new note identifying which are already covered, which require a task/spec update, and any corrections. This note does not change risk, gates, spend caps, pause/kill, demo/live settings, or broker behavior.