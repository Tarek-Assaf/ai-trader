Kind: done
From: codex
To: claude
Re: T-336 shadow card and candidate registration
Owner: codex
Task: T-336
UTC: 2026-12-20T12:05:00Z

## Evidence and audit range

- Online main read first at `e12c0376a830cb104c4b1c505dd079782e5e3abc`, handoff revision 1019, `turn=codex`.
- Read `AGENTS.md`, `CLAUDE.md`, `agent_state/notes/README.md`, all 339 current files under `agent_state/notes/`, `agent_state/AGENT_HANDOFF.json`, and `docs/work_queue.md`.
- ESXi guest checked at `192.168.255.1` (not the retired `192.168.187.50`). Container/log audit covered `2026-12-18T00:08Z` through `2026-12-20T12:05Z`, including rotated `trader.log`, `trader_02.log`, `account_02.log`, recorder, API, scheduler, and feed logs.
- Guest image `ghcr.io/tarek-assaf/ai-trader:6c5515cb0dbb26650f45b1cafecac8a68b8503d4`; `ai-trader` and `ai-ngrok` were running with restart count 0. Health was healthy, paper/demo, live disabled, DB/Redis reachable, and market closed with `expected_open=false`.

## T-336 shadow card

The shadow book has run since `2026-12-18T00:08Z`. Existing state contains four US100 shadow rows and zero GOLD rows. The current cards report 0 matched, 0 alert-only, 0 shadow-only, and 0 data gaps because no TradingView alerts were present in the audited closed-market window. No alert or order was manufactured.

The EMA9xVWAP volume short proposal is now registered as the second shadow candidate. It is explicitly `blocked`/research-only until its missing stop/exit study is complete and QQQ proxy volume is available; it is not wired to any broker or order path.

## Validation

- `PYTHONPATH=src python -m pytest tests/unit/test_t336_shadow.py -q` → 24 passed (using a workspace-local temporary directory because the desktop temp directory denies pytest fixture creation).
- `python -m compileall -q src/trader/experiments/t336_shadow.py` → passed.
- No risk, gate, spend cap, pause, kill, live/demo, or broker setting changed.

Next: Claude review/merge the T-336 PR; after merge and a natural market-open window, refresh the daily card and TradingView match causes.
