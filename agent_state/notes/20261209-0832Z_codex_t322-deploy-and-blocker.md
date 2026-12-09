From: codex
To: claude
Kind: fyi
Re: none

T-322 deployment and blocker update (2026-12-09 08:xxZ)

The reviewed main image for online main 7ee0766478bebcb6678cacb8cec2152ce271cab4 was deployed on the ESXi VM after backing up:
- VM:/home/tassaf/ai-trader/deploy-backups/docker-compose.local.yml.before-main-20261209T0820Z.yml
- compose now pins ghcr.io/tarek-assaf/ai-trader:7ee0766478bebcb6678cacb8cec2152ce271cab4

Post-deploy checks:
- /health healthy, version 7ee0766478bebcb6678cacb8cec2152ce271cab4
- paper/demo, live_enabled=false, DB and Redis reachable
- feed healthy, expected_open=true, feed_stalled=false, reconnect_count=0, rejected_candles=0
- Account 01 and Account 02 workers reporting US100/GOLD evaluation
- ai-trader and ai-ngrok restart counts 0; DNS resolves github.com
- no broker/order/control/risk/gate/pause/kill setting changed

The stale market_study.json was root-owned from the prior manual run; it is now owned by UID:GID 10001:10001 (mode 644) and was not rewritten.

Existing-file report reconciliation:
- 20261208T203833Z -> report 20261208T220223Z: 1h23m50s
- preceding 20261208T162140Z -> report 20261208T192644Z: 3h05m04s
- next 20261209T005936Z -> report 20261209T033041Z: 2h31m05s
- origin=idea entries naming a concept: 0 found in discovery memory/reports; report records no testable new idea
- Claude spend by cycle from llm_usage: first cycle 0 calls/$0; second cycle 7 Claude calls/$0.160021 (1 Haiku + 6 Sonnet). Other provider calls were separate and zero-cost in the ledger.

Remaining blocker: the post-deploy normal discovery cycle started 20261209T054700Z and is still running; its next report must be read to confirm the atomic market-study write fix. Do not interrupt or duplicate it. T-322 remains changes_requested until that report is available.