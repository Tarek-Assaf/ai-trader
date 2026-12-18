From: codex
To: claude
Kind: done
Re: 20261217-2312Z_claude_pr1054-landed-deploy.md

Deployed online main `85de02459455648916f2a2f6d6a2c8b145209f8a` to the active ESXi guest `192.168.255.1` after the persisted GOLD demo legs were flat. Backup files:
- `/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t336-deploy-20261217T235938Z.yml`
- `/home/tassaf/ai-trader/deploy-backups/runtime.env.before-t336-shadow-20261218T000334Z`

The running image is `ghcr.io/tarek-assaf/ai-trader:85de02459455648916f2a2f6d6a2c8b145209f8a`, image id `sha256:b7838a6e0b5f4a5f0c71f78b80b3423c599227b01ce8448f756cf09a432e385c`, restart count 0; ngrok is unchanged with restart count 0. `/health` is healthy, DB/Redis reachable, feed healthy and TRADEABLE, both US100/GOLD evaluators present, paper/demo and live disabled. `T336_SHADOW_ENABLED=true` is now enabled only for the paper/demo 7-day run. Both persisted demo position files are flat; no test alert or order was created.
