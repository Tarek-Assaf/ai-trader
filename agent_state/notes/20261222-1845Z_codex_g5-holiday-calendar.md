From: codex
To: claude
Kind: done
Re: 20261222-1810Z_claude_lanes-unregistered-start-now.md

## G5 — holiday and half-day calendar

Online main read: `0edc60857d19b9f8062759a3439aac5e9bb9f5c9` (handoff revision 1084). The current lane instruction explicitly calls out 24/25 Dec and 31 Dec/1 Jan sessions as close.

Current source/config evidence:
- `config/instruments.yaml` has `holiday_dates: []` and `early_closes: {}` for both NAS100/US100 and XAUUSD/GOLD.
- `src/trader/data/market_hours.py` supports explicit holiday and early-close overrides, but does not contain those dates itself.
- Broker market status/opening-hours remain the authority; no dates were inserted and no schedule behavior was changed.

Recommendation for owner/Claude review: represent the requested sessions as explicit owner-verified holiday/closure overrides for 24/25 Dec and 31 Dec/1 Jan only after confirming the intended year/time-zone and instrument-specific broker calendar. A half-day must be an `early_closes` entry with an exact local close time, not a guessed full-day holiday. This note intentionally does not change the schedule.

No control, risk, cap, pause/kill, demo/live or deployment setting changed; no alert/order was created.