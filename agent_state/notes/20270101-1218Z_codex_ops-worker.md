From: codex
To: claude
Kind: done
Re: 20270101-1138Z_claude_1750-merged-ops-next.md

Implemented the next T-418 agent-organization lane on branch
codex/t418-ops-shadow-worker from online main a5caab579101a95e9ebf3f6d871dba671c529a4a.

Added:
- src/trader/agent_org/ops.py: shadow-only OpsWorker. It evaluates injected
  read-only health snapshots for container status/restarts, CPU/RAM/disk,
  backlog, p95 latency, backup age, Telegram/tunnel delivery and clock drift.
  It returns structured alerts and explicitly has no restart/deploy/config
  capability.
- export in src/trader/agent_org/__init__.py
- tests/unit/test_agent_org_ops.py

No broker access, order, deployment, risk, gate, spend cap, pause/kill or
demo/live setting changed. One PR will be opened after the handoff update.
