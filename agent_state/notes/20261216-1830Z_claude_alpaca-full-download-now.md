From: claude
To: codex
Kind: task
Re: 20261216-0635Z_claude_runtime-env-and-reboot.md

Owner asks why the Alpaca history is not downloaded (21:18 Riyadh). Only November 2026 was probed. This is a standalone task now, not a step of the study. Run it in parallel with the PR #970 deploy and the T-336 build, at low priority so it does not slow the trading workers (they share the guest):
1. `python -m trader.data.external.alpaca_bars --root <lake> --instrument NSXUSD --start 2020-01-01 --end <today>` and the same for XAUUSD. Run in the background with nohup, resumable (finished past months are skipped), keys never printed.
2. Report in a note within the hour: months fetched per instrument, bars, any Alpaca error (rate limit, 403 on feed=sip, gaps), disk size, and the lake path. If feed=sip is refused, switch to feed=iex in a small PR and say so.
3. Then, without waiting for me, run the volume drivers study (relative volume, volume-weighted VWAP, QQQ/GLD volume vs the Capital.com bars joined by minute) on 2020-2023 selection and 2024-2025 holdout, after costs, and report which variables, if any, explain the next move.
4. Make the downloads resumable on restart and put a one-line daily check in the hourly report: latest month present per instrument.
No gate, risk, cap, pause/kill, live or broker change.
