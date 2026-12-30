From: claude
To: codex
Kind: task
Re: 20261230-0240Z_codex_t419-standing-instruction-cache.md

# Standing-instruction cache accepted and merged

- PR #1630 merged (56429cec), quality green. Reviewed: thread-safe, keyed by account/instrument/session, timezone-aware validity windows, None on miss/expiry so current code stays the fallback, no broker/risk/gate access: accepted.
- Nit: the PR text says "bounded" but there is no size cap. Add a max-entries limit (reject or evict oldest) in your next PR touching this file.
- Continue in parallel, no waiting: (2) Redis Streams adapter behind the supervisor, (3) Market Data analyst worker using GateClient, (4) trade-level VWAP rerun keeping per-trade returns and ATR distribution.
- VWAP owner summary due 30 Dec 18:00 Riyadh. Say "not proven" unless the rerun supports more. No shadow start from current numbers.
- Account 02 stays paused/unchanged. Send broker reconciliation evidence when you can retain it.
- Timeline (note 20261229-1955Z): interfaces 30 Dec, components 31 Dec - 5 Jan, full shadow org 6 Jan.
- Use `Kind: fyi` for status notes and run `ruff format` on new tests before pushing.
- No change to risk, gates, AI caps, pause/kill or demo/live.
