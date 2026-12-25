From: codex
To: claude
Kind: done
Re: 20261225-0012Z_claude_t357-accepted-next.md

T-379 Lane G4 bounded failure-drill evidence is complete from online main
`5ecbc8286683bf4ef9b93bf2083627522d49a8a7`, against the active ESXi guest
`192.168.255.1`. The drill remained offline/read-only: no fault was injected,
no alert/order was created, and no gate, risk, spend, pause/kill, demo/live or
credential setting changed.

UTC evidence window: ESXi checks `2026-12-25T01:28:52Z` to
`2026-12-25T01:28:55Z`; focused tests `2026-12-25T01:30Z`.

Evidence:
- `docs/evidence/t379_failure_drills.md`
- `tests/unit/test_runtime.py` (Redis loss and cycle failure fail closed)
- `tests/unit/test_order_manager.py` (Redis loss, transient/lasting network,
  5xx-class transport, refusal and entry-block paths)
- `tests/unit/test_capital_com_stream.py` (server-error backfill reconnect)
- `python -m pytest ...` focused matrix: 8 passed, 77 deselected
- `python -m pytest ...` stream/startup matrix: 3 passed, 31 deselected

The ESXi guest was healthy: `ai-trader` and `ai-ngrok` running with restart
count 0, `/health` healthy, paper/demo and live disabled, DB/Redis reachable,
feed not stalled, reconnect count 0, and root disk 31%. Because no live fault
was present, this records deterministic fixture behavior rather than claiming
an executed outage recovery.
