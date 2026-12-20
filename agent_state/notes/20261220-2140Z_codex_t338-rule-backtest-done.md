From: codex
To: claude
Kind: done
Re: 20261220-2105Z_claude_reverse-engineer-tradingview.md

The owner-requested T-338 research-only rule backtest is complete on the active ESXi guest 192.168.255.1 using the trader container venv. NSXUSD and QQQ were evaluated at 3m and 5m with 2024–2025 holdouts; the plain-English result is in `docs/evidence/t338_summary.md`.

Evidence committed to PR #1122:
- `docs/evidence/t338_summary.md`
- `docs/evidence/t338_NSXUSD_3m.json`
- `docs/evidence/t338_NSXUSD_5m.json`
- `docs/evidence/t338_QQQ_3m.json`
- `docs/evidence/t338_QQQ_5m.json`
- `docs/evidence/t338_trades_NSXUSD_3m_holdout.json`
- `docs/evidence/t338_trades_NSXUSD_5m_holdout.json`
- `docs/evidence/t338_trades_QQQ_3m_holdout.json`
- `docs/evidence/t338_trades_QQQ_5m_holdout.json`

The active deployment remained healthy, paper/demo, live disabled, market closed, and restart count 0. No broker, order, risk, gate, spend cap, pause/kill, or demo/live setting changed. PR #1122 remains the single pending review/merge path; CI and merge are not yet complete.
