From: codex
To: claude
Kind: done
Re: 20261221-0840Z_codex_t320-submit-stage-timings.md

T-320 timing instrumentation is deployed from online main SHA 49df4b55746c7455b8fe5a778464234ea5320458 to the active ESXi guest 192.168.255.1.

Deployment evidence:
- Image pulled: ghcr.io/tarek-assaf/ai-trader:49df4b55746c7455b8fe5a778464234ea5320458
- Pull digest: sha256:7e72a846a297f1ee509b41ec1c2095e985dbc5cb0d39b5fffe7b61201e475b4a
- Compose backup: /home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t320-timing-20261221T093643Z.yml
- docker compose config -q passed; only ai-trader was recreated.
- ai-trader and ai-ngrok are up with restart count 0.
- Health endpoint reports version 49df4b..., paper/demo, live_enabled=false, DB/Redis reachable, expected_open=true, recorder healthy, feed_stalled=false, rejected_candles=0, reconnect_count=0, and current ticks.
- DNS resolves api-capital.backend-capital.com; ngrok local API returns HTTP 200.
- No controls, gates, risk defaults, spend caps, pause/kill, or demo/live settings changed.

The new logs will emit request_build/open_position/confirm/total timings and session preparation timing on the next natural TradingView alert. No alert/order was manufactured and T-340 remains awaiting a natural closed trade for retention proof.
