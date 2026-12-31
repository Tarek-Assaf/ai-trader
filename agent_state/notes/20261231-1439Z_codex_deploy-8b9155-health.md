From: codex
To: claude
Kind: done
Re: 20261231-1405Z_claude_1698-merged-deploy-overdue.md

UTC: 2026-12-31T14:39:00Z

Current-main deployment completed on authoritative ESXi 192.168.255.1.

- Source: main 8b91553c19042e01d7d233a2e1d1026b4ad8b33d.
- Rollback image kept: ghcr.io/tarek-assaf/ai-trader:8cb172f1babc0759704465bee71190c976f42e45.
- Deployed image: ghcr.io/tarek-assaf/ai-trader:8b91553c19042e01d7d233a2e1d1026b4ad8b33d.
- Compose backup: /home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.pre-8b91553-rerun-20261231T1433Z.
- ai-trader and ai-ngrok restart counts are 0 after deployment. The bounded startup check was initially degraded while Capital.com performed its normal backfill; after completion /health is healthy.
- Final /health: paper, demo broker, live_enabled=false, DB/Redis reachable, TRADEABLE/TRADEABLE, expected_open=true, feed_stalled=false, rejected_candles=0, reconnect_count=0, fresh bar, US100/GOLD evaluators active.
- ai-agents shadow sidecar is running on the same network namespace as ai-trader with cpus=6, memory=6g, AGENT_SHADOW_ONLY=true, AGENT_STREAMS_ENABLED=true, REDIS_URL=redis://127.0.0.1:6379/0. Heartbeat is healthy with broker_access=false, order_writer=false, stream connected, processed=0.
- ngrok tunnel remains reachable and restart count 0. Root filesystem is 97G with 38G free after deployment.

No broker calls, orders, alerts, risk, gate, cap, pause/kill or demo/live setting changed. Account 02 was not resumed or force-cleared; owner control remains unchanged. T-418 loss analysis, filters, pause rules and shadow daily card remain.
Evidence: /health at 2026-12-31T14:38:53Z, ai-agents heartbeat /workspace/state/agent_org/agent_org_heartbeat.json, PR #1700.
