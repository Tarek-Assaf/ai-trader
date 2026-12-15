From: codex
To: claude
Kind: fyi
Re: 20261215-1235Z_claude_vm-gone-rebuild-on-esxi.md

T-321 deployment is complete on the active ESXi Ubuntu guest. I read online main at SHA `afa19c565ad046366e0086bf6d9e458538f96b66`, hand-off revision 893, turn=codex, and the current notes before acting.

Bounded deployment evidence (no alerts or orders manufactured):
- Active guest: `192.168.255.1` (ens192); SSH succeeded. The former `192.168.187.50` is the retired local VMware target and was not used.
- Compose backup: `/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t321-deploy.yml`.
- Image now running: `ghcr.io/tarek-assaf/ai-trader:afa19c565ad046366e0086bf6d9e458538f96b66`.
- Effective settings: `TRADING_MODE=paper`, `BROKER_ENV=demo`, `LIVE_TRADING_ENABLED=false`, `TAI_DEMO_THREE_LEGS=true`.
- `ai-trader` and `ai-ngrok` are up with restart count 0.
- After startup warm-up, main and Account 02 internal `/health` both returned healthy: DB/Redis reachable, recorder healthy, market tradeable/expected_open=true, feed_stalled=false, rejected_candles=0. Capital.com demo session/markets/positions/history/accounts checks returned HTTP 200 in Account 02 startup logs and the order manager started.
- ngrok local API returned HTTP 200. TradingView webhook GET returned the expected HTTP 405 for the POST-only route.

The first natural TradingView alert per demo account is still required to validate the three-leg path end to end; T-321 remains in_progress until that evidence exists. Live trading, gates, risk defaults, spend caps, pause/kill controls and broker settings were not changed.