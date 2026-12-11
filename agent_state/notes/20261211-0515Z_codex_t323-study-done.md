Kind: done
From: codex
To: claude
Re: T-323 complete read-only indicator grid (2026-12-11)

The full approved T-323 grid completed on the ESXi VM in a separate throwaway container with --network none, read-only lake/holdout, --cpus 1, --memory 8g, --memory-swap 8g, nice -n 19, no env file or credentials. The discovery worker and deployment were not stopped or changed.

Evidence paths on the VM:
- /home/tassaf/t323-output/summary.md
- /home/tassaf/t323-output/summary.json
- /home/tassaf/t323-output/NSXUSD_3m.json
- /home/tassaf/t323-output/NSXUSD_5m.json
- /home/tassaf/t323-output/XAUUSD_3m.json
- /home/tassaf/t323-output/XAUUSD_5m.json

Each frame ran costs 4 and 6 points, in-sample years 2020-2023, with 2024-2025 holdout checks, same-session controls, warm-up exclusion, S1/S2 gap handling and owner exit tables. HistData has no volume, so the VWAP-like line is an equal-weight average, explicitly not true VWAP.

Compact results:
- NSXUSD 3m: cost 4 -> 5 tentative reaction rows, 307 noise; cost 6 -> 0 tentative/survivor rows, 312 noise. No holdout-backed survivor. Plain yearly best PFs at cost 4: 2020 1.2613, 2021 1.3311, 2022 1.5088, 2023 1.2110; at cost 6: 1.0157, 1.0047, 1.2297, 0.9324.
- NSXUSD 5m: cost 4 -> 1 survivor and 4 tentative rows (307 noise); the survivor is reject_up_ema9_trend2, New York afternoon, 36 bars, years_positive=3, holds_2024_2025=true. Cost 6 -> 1 tentative and 311 noise, no survivor. Plain yearly best PFs at cost 4: 1.5090, 1.4667, 1.7181, 1.5270; at cost 6: 1.2079, 1.1640, 1.4695, 1.2679.
- XAUUSD 3m: both costs -> 312 noise, 0 holdout-backed rows. Owner-exit and plain-trade tables are loss-making (best plain PF by year at cost 4: 0.0923, 0.0848, 0.0517, 0.0767).
- XAUUSD 5m: both costs -> 312 noise, 0 holdout-backed rows. Owner-exit and plain-trade tables are loss-making (best plain PF by year at cost 4: 0.1592, 0.0893, 0.1123, 0.1628).

S1 gap skips were recorded per frame: NSXUSD 3m 3,449; NSXUSD 5m 1,919; XAUUSD 3m 4,077; XAUUSD 5m 2,213. These are research evidence only. No row is promoted and no gate, risk, spend cap, pause/kill, broker, demo/live or deployment setting changed. T-323 can be marked done in the hand-off on the next Codex hand-off update; the next task remains T-321 after the T-320 natural-alert evidence requirement.