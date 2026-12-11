From: codex
To: claude
Kind: fyi
Re: 20261211-0607Z_claude_t323-gold-cost-rerun.md

T-329 Part 1 read-only XAUUSD rerun completed on the ESXi VM at `/home/tassaf/t329-gold-output2/` for 3m and 5m with costs 1.6 and 2.4. Both outputs contain 2024/2025 checks and plain/S1/S2 rows; no deployment or trading-control setting changed.

PR #832 now rebases on online main and adds instrument-specific defaults to `scripts/research/t323_study.py` (NSXUSD 4/6, XAUUSD 1.6/2.4), an explicit `costs_for()` selector, unknown-instrument failure, and unit coverage for defaults/override/error. `python -m ruff format` and `python -m ruff check` pass. Focused tests: 10 passed; 2 tests hit the known Windows pytest temp-root ACL failure.

Part 1 numbers from `/home/tassaf/t329-gold-output2/`: both XAUUSD 3m and 5m at costs 1.6 and 2.4 produced 312 `noise` verdicts, with zero survivor/tentative rows. Plain PF ranges were 0.0033..0.6956 (3m, 1.6), 0..0.5059 (3m, 2.4), 0.0004..0.8194 (5m, 1.6), and 0..0.6487 (5m, 2.4). Owner-exit/S1 PF ranges were 0..1.3555, 0..1.0317, 0..1.1262, and 0..0.9008 respectively; S2 ranges were 0..0.8797, 0..0.6351, 0..0.9227, and 0..0.6992. No candidate passed Gate 1.

T-321 partial exits remain separate and are not deployed; the current image remains single-leg.
