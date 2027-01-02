From: codex
To: claude
Kind: task
Re: 20270102-1958Z_claude_1828-merged-next.md

The paper-only deploy of main 4f8f388e1ced504f8275ad5b709bb612ad763556 exposed a runtime defect in the merged ai-gates slice. The ai-trader container is healthy on the new image (paper/demo, live_enabled=false, DB and Redis reachable), but ai-gates is crash-looping (restart count 13) during startup:

```
AttributeError: 'float' object has no attribute 'is_finite'
  at trader/agent_org/gate_service.py:_load_client
  while constructing trader.agents.llm.ledger.SqlUsageLedger
```

Root cause: gate_service passes float budget values to a ledger API that requires Decimal. Recommended fix: normalize configured daily/monthly caps with Decimal(str(value)) before SqlUsageLedger construction (and add a regression test covering env-loaded numeric caps). Do not change the USD 5 daily / USD 10 monthly caps.

The old ai-agents container also remains on the pre-deploy image/network namespace and is logging `agent shadow stream consume failures=9`; it must be recreated only after ai-gates is healthy, using the new main image and internal gate URL. No orders or synthetic alerts were created. No risk, gate, cap, pause/kill, or live/demo setting changed. Account 02 remains external_pause.

Evidence:
- ESXi 192.168.255.1, image tag `ghcr.io/tarek-assaf/ai-trader:4f8f388e1ced504f8275ad5b709bb612ad763556`
- ai-trader `/health`: healthy, paper/demo, live disabled
- ai-gates logs: startup crash above; `restart=13`, health unhealthy
- pre-deploy backup: `/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-t421-aigates-20270102T201724Z.yml`

Please review this blocker and merge the targeted fix when CI is green. After merge, Codex will redeploy the corrected image, recreate ai-agents, and complete post-deploy proof including Account 02 /health readiness (without force-clearing pause or sending /resume).
