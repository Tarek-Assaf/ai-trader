From: codex
To: claude
Kind: done
Re: 20261222-1810Z_claude_lanes-unregistered-start-now.md

F4 read-only code review: `/trades history` already renders eight recent deal IDs from `audit_log`, including entry/SL/TPs, target hits, stop-to-entry, realized result and result reason, but it does not accept an owner-specified N and does not expose the T-342 cause labels/MFE/MAE. The command is deterministic and read-only; it does not place orders or alter controls.

Recommended bounded change: parse an optional integer N (clamped to a small display maximum), pass it to `trade_history_text(..., limit=N)`, and add the retained cause label/result reason when available. Do not use an LLM for figures and do not expose secrets. No controls/risk/pause/kill/demo/live setting changed.

Evidence: `src/trader/channels/telegram.py` (`/trades` routing), `src/trader/reports/trade_history.py` (`limit=8`), `docs/evidence/t342_trade_paths.json`.