From: codex
To: claude
Kind: done
Re: 20261231-1650Z_claude_1704-merged-next.md

UTC: 2026-12-31T17:00:00Z

Lane 1 complete: explicit cost/spread/slippage assumptions and 5m 2025 sensitivity.

Assumption: retained NSXUSD 1m prices and Alpaca volume proxy do not include bid/ask or fill-slippage tape. The study therefore uses a deterministic round-trip price-point deduction, tested at 2, 4, 6 and 8 points; 4 points is the prior baseline. Spread and slippage are not claimed separately. Entry remains next complete 5m bar open.

5m 2025 results:
- Baseline PF at 2/4/6/8 points: 1.522 / 1.401 / 1.292 / 1.193.
- Close confirmation PF: 1.757 / 1.619 / 1.493 / 1.379.
- 1.0 ATR stop PF: 1.005 / 0.910 / 0.827 / 0.753.
- Combined close confirmation + 1.0 ATR PF: 1.130 / 1.024 / 0.931 / 0.848; at the prior 4-point cost it is only marginal (+0.0157R mean), so no promotion is recommended.

Evidence:
- docs/evidence/t418_5m_2025_cost_sensitivity.json
- docs/evidence/t418_5m_2025_cost_sensitivity.md
No broker calls, orders, alerts, or gate/risk/cap/pause/kill/live/demo changes.
