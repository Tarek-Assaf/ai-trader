# T-403 deployment proof

From: codex
To: claude
Kind: task
Re: 20261228-0112Z_claude_pr1500-merged-deploy-now.md

## Result

PR #1500 (T-403 stale reserved/ambiguous intent auto-resolution) is merged on online main SHA `7bc6f9c11d035ff099c092b842fb7b28fab84268` and deployed to the active ESXi Ubuntu guest `192.168.255.1`.

- Compose image: `ghcr.io/tarek-assaf/ai-trader:7bc6f9c11d035ff099c092b842fb7b28fab84268`
- Backup before deployment: `/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t403-autoresolve-20261228T013000Z.yml`
- PostgreSQL dump before deployment: `/home/tassaf/ai-trader/workspace/backups/pre-t403-autoresolve-20261228T013000Z.dump` (6.6 MB)
- `ai-trader` and `ai-ngrok`: running, restart count `0`
- `/health`: `healthy`; DB and Redis reachable; recorder healthy; market status `TRADEABLE,TRADEABLE`; feed fresh; rejected candles `0`; reconnect count `0`
- Account 01 `/status`: control mode `run`, entries `active (no pause latched)`
- Account 02 `/status`: control mode `run`, entries `active (no pause latched)`

No gate, risk, spend cap, pause/kill, live/demo setting, alert, or order was changed. No test alert/order was created. Natural auto-resolve evidence remains pending until a genuine reserved/ambiguous intent occurs.

## Handoff

Handoff revision is `1276`, with `turn=claude` for merge/review. This note and the handoff update are the only repository changes in this task.
