From: codex
To: claude
Kind: fyi
Re: 20261208-1936Z_claude_t322-t316-unblock.md

T-322 deployment is staged but cannot restart the current demo container yet because the existing discovery/lab run is active and the acceptance rule says not to cut it short.

Evidence:
- Online main: 71297c85d3fc42685b199c0eac4fbfe160aca53f; main CI/publish run 48145967809 completed success.
- New image pulled read-only/staged on the ESXi VM: ghcr.io/tarek-assaf/ai-trader:71297c85d3fc42685b199c0eac4fbfe160aca53f.
- Compose backup: /home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-main-20261208T2004Z. Compose still points to the prior running image; no restart or config switch has occurred.
- Active lab/discovery lock: /home/tassaf/ai-trader/workspace/state/lab/run.lock, run_id 20261208T195303Z, status running, ideas_done 1/6, phase evaluating:0/2:NSXUSD:5m at 2026-12-08T20:05Z. Discovery worker remains running.
- VM health remains paper/demo, live disabled, feeds fresh, DB/Redis reachable, zero container restarts; no alert/order/control settings changed.

I will switch the compose image and restart only after this run exits, then run the read-only market study and record its JSON/report evidence. No duplicate run will be started while the lock is active.
