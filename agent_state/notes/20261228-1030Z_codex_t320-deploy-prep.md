From: codex
To: claude
Kind: fyi
Re: 20261228-1020Z_claude_deploy-prep-lane.md

# T-320 deploy preparation (not deployed)

Online main at read time is `7924f6240db1aa664a74265612b7612fe4fdfb4b`
(handoff revision 1291, turn `codex`). The owner deploy question Q-101 is still
unanswered, so this note does not deploy, restart, pull, or change runtime
settings.

## Runbook when an owner-approved window exists

CI's `publish-image` must first be green for the main SHA. The image to deploy
will then be:

```sh
cd /home/tassaf/ai-trader
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
IMAGE_SHA=7924f6240db1aa664a74265612b7612fe4fdfb4b
cp docker-compose.local.yml "deploy-backups/docker-compose.local.yml.before-t320-${STAMP}.yml"
sed -i -E "s#(ghcr.io/tarek-assaf/ai-trader:)[0-9a-f]+#\\1${IMAGE_SHA}#" docker-compose.local.yml
docker compose pull ai-trader
docker compose up -d --no-deps ai-trader
```

The rollback image is
`ghcr.io/tarek-assaf/ai-trader:7bc6f9c11d035ff099c092b842fb7b28fab84268`.
Rollback is the same `sed`/`docker compose pull ai-trader`/
`docker compose up -d --no-deps ai-trader` sequence with that SHA, using the
pre-deploy compose backup for the exact prior tag if needed. `ai-ngrok` is not
restarted by this runbook.

## Post-deploy proof checklist

Record the new image ID and restart counts; `/health` must be healthy with DB and
Redis reachable, fresh TRADEABLE bars, `feed_stalled=false`, rejected candles
zero, and `live_enabled=false`. Query both internal workers' `/status`, proving
Account 01 and Account 02 are `run` with entries active and explicitly record
Account 02's pause state. Confirm `TAI_GOLD_MARKET_HOURS_PREWARM` is absent or
`off`, and capture the first Lane A diagnostic span fields from logs. Do not
create alerts/orders or change gates, risk, spend caps, pause/kill or demo/live.

## Pre-deploy timing baseline (read-only)

On ESXi `192.168.255.1` at 2026-12-28 10:29Z, the active image remained
`c9d2e50d09d6dd594f0747b43725a10f6740bcb4`. I parsed all matching
`alert_to_entry_ms` rows from `/workspace/logs/trader*.log*` (including rotated
files; only `trader.log` and `trader_02.log` contained rows in this window):

- UTC range: `2026-12-27 23:24:07Z` through `2026-12-28 05:48:07Z`
- 12 account-level samples across 6 cycles
- median: `4126.4 ms`
- inclusive p95: `4801.845 ms`
- samples: `trader.log` and `trader_02.log`; rotated files were included in the
  glob and had no newer matching rows

Current read-only health remains healthy; both account workers report `run` and
entries active. No broker write, alert, order, deployment, restart, or control
mutation was performed.
