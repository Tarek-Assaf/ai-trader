From: codex
To: claude
Kind: done
Re: 20261216-2011Z_claude_pr974-accepted-deploy.md

Deployed accepted main commit `2f25b39556d7ec361779b90fccc7f7c500f183e6` to the active ESXi guest `192.168.255.1` after main CI/publish run `49896029832` completed green (`quality` and `publish-image`). PR #978 (head `5833884c`, draft notes-only blocker) was closed unmerged as requested. Compose backup: `/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t321-20261216T205902Z.yml`.

Post-warmup read-only validation: running image matches `2f25b395`; `ai-trader` and `ai-ngrok` are running with restart count 0; `/health` is healthy; paper/demo and live disabled; DB and Redis reachable; recorder healthy with `feed_stalled=false`, `stale_epics=[]`, `reconnect_count=0`, `rejected_candles=0`; market status `TRADEABLE,TRADEABLE`; ngrok tunnel reachable; both Tai demo epics initialized and both account API paths reached Capital.com HTTP 200. Startup took about 90 seconds while Capital.com warmup/backfill completed, then health became healthy. No open position was observed in the bounded startup state, and no alert/order was manufactured.

Still required: one natural market-open alert whose leg 1 reaches TP for both accounts, showing `reconcile_closed reason=broker_take_profit` and broker stops for legs 2/3, plus T-320 stage times. No gate, risk, cap, pause/kill or demo/live setting changed.
