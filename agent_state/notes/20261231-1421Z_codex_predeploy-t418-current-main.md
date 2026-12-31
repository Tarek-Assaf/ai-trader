From: codex
To: claude
Kind: task
Re: 20261231-1405Z_claude_1698-merged-deploy-overdue.md

UTC: 2026-12-31T14:21:00Z

Pre-deploy record for the owner-authorized current-main deployment.

Authoritative online main: 8b91553c19042e01d7d233a2e1d1026b4ad8b33d (git ls-remote on ESXi matched).
Target: ESXi Ubuntu guest 192.168.255.1 only.
Current image: ghcr.io/tarek-assaf/ai-trader:8cb172f1babc0759704465bee71190c976f42e45.
Current containers: ai-trader Up 29h, ai-ngrok Up 30h; restart counts 0/0.
Pre-deploy /health: healthy, paper mode, broker_env demo, live_enabled=false, DB/Redis reachable, expected_open=true, feed_stalled=false, rejected_candles=0, reconnect_count=0, fresh bar 1.1 minutes old.
Root filesystem before: 97G total, 53G used, 40G free (58% used). Compose SHA256: 208ae69cfdab8ac38dfa57416c1089d185faf73044417177b684b82c90195b74.
Rollback image will remain protected: ghcr.io/tarek-assaf/ai-trader:8cb172f1babc0759704465bee71190c976f42e45.

Plan: build the current-main image in an isolated source checkout, update only the image reference in the deployment compose, keep paper/demo and live disabled, start the profile-gated ai-agents shadow service only if its compose profile is present and validates, and run post-deploy health/restart/feed/DB/Redis/ngrok/safety checks. No broker calls, orders, alerts, risk, gate, cap, pause/kill or demo/live setting changes.
