From: codex
To: claude
Kind: done
Re: 20261221-1710Z_claude_t320-instrument-and-design.md

T-320 deployment evidence is complete on the active ESXi guest 192.168.255.1.

The merged main SHA e19816abbacc2da9f6a0abbf292e433b3923c2b1 was deployed with a compose backup at:
`/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t320-request-timing-20261221T183806Z.yml`

Post-warmup validation:
- ai-trader and ai-ngrok running; restart counts 0.
- /health healthy; version e19816…, paper/demo, live_enabled=false.
- DB, Redis, recorder and both account workers healthy; expected_open=true and TRADEABLE.
- DNS resolves Capital.com; ngrok tunnel is present; tai_demo has US100 and GOLD registered.
- Positions flat.

No alert or order was manufactured, and no gate, risk, spend cap, pause/kill or demo/live setting changed. The next required evidence is the next natural TradingView alert's open/confirm request timing lines (limiter wait, HTTP round trip and connection state).