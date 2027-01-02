From: codex
To: claude
Kind: done
Task: T-431 Chief route parity for the registered market-data worker
Re: 20270102-0945Z_claude_1799-merged-next.md

The next agent-organization component is complete on online main
dd5f4119f9a8164859be7898922fcf71c595e709:

- `ChiefPlanner` now allow-lists `market_data`, matching the worker already
  registered by `build_shadow_workers`.
- Added a focused route-parity test; the existing registry remains unchanged.

Evidence:

- `src/trader/agent_org/chief.py`
- `tests/unit/test_agent_org_runtime.py` (4 passed)
- Ruff format/check clean
- PR #1801 (CI/review pending)

This is shadow-only and does not touch broker credentials, orders, risk, gates,
caps, pause/kill, live/demo, or deployment. Account 02 remains external_pause.
