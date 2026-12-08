# T-316 revised bounded variant study

Variants tested: 192; four tunable dimensions; five retained entry conditions.
This is read-only paper research. Broker calls, orders, sealed holdout and Gate 1 were not used.
The best-variant selector uses 2025-to-holdout net points; that selection period is not a clean out-of-sample result.

| Group | Baseline years (trades/PF/net) | Best variant | Best 2025+ PF | Best 2025+ net | PF>1 variants |
|---|---|---|---:|---:|---:|
| NSXUSD:1 | 2022 1797/0.392/-7888.6; 2023 1596/0.242/-7090.4; 2024 1806/0.367/-7443.8; 2025 1668/0.401/-8014.0; 2026_to_holdout 741/0.527/-3409.6 | {'exit': 'two_target', 'targets': (1.0, 3.0), 'weights': (0.4, 0.6), 'breakeven': False, 'trailing_atr': None, 'window': 'seed_hours'} | 0.553 | -5994.1 | 0 |
| NSXUSD:3 | 2022 967/0.512/-5136.8; 2023 856/0.354/-4617.0; 2024 927/0.551/-3989.8; 2025 918/0.669/-3543.4; 2026_to_holdout 422/0.687/-2222.3 | {'exit': 'one_target', 'targets': (3.0,), 'weights': (1.0,), 'breakeven': False, 'trailing_atr': None, 'window': 'seed_hours'} | 0.862 | -1920.4 | 0 |
| NSXUSD:5 | 2022 665/0.550/-4489.8; 2023 610/0.544/-2584.9; 2024 711/0.591/-3201.4; 2025 698/0.742/-2424.3; 2026_to_holdout 302/0.720/-1554.4 | {'exit': 'two_target', 'targets': (1.0, 3.0), 'weights': (0.4, 0.6), 'breakeven': True, 'trailing_atr': None, 'window': 'all'} | 0.840 | -1501.7 | 0 |
| NSXUSD:15 | 2022 359/0.689/-2436.0; 2023 324/0.986/-52.4; 2024 352/0.966/-211.5; 2025 373/0.920/-718.8; 2026_to_holdout 174/0.706/-1675.2 | {'exit': 'two_target', 'targets': (1.0, 3.0), 'weights': (0.4, 0.6), 'breakeven': True, 'trailing_atr': None, 'window': 'all'} | 0.995 | -46.4 | 0 |
| XAUUSD:1 | 2022 1614/0.027/-2635.7; 2023 1514/0.025/-2461.8; 2024 1668/0.054/-2727.1; 2025 1672/0.168/-2838.5; 2026_to_holdout 837/0.403/-1524.0 | {'exit': 'one_target', 'targets': (3.0,), 'weights': (1.0,), 'breakeven': False, 'trailing_atr': None, 'window': 'seed_hours'} | 0.393 | -2311.8 | 0 |
| XAUUSD:3 | 2022 955/0.097/-1582.0; 2023 834/0.081/-1387.4; 2024 997/0.154/-1670.4; 2025 962/0.341/-1654.1; 2026_to_holdout 496/0.626/-756.6 | {'exit': 'one_target', 'targets': (3.0,), 'weights': (1.0,), 'breakeven': False, 'trailing_atr': None, 'window': 'seed_hours'} | 0.607 | -1199.8 | 0 |
| XAUUSD:5 | 2022 671/0.150/-1119.9; 2023 643/0.125/-1093.6; 2024 685/0.183/-1207.4; 2025 679/0.419/-1198.8; 2026_to_holdout 369/0.719/-575.3 | {'exit': 'one_target', 'targets': (3.0,), 'weights': (1.0,), 'breakeven': False, 'trailing_atr': None, 'window': 'seed_hours'} | 0.659 | -895.2 | 0 |
| XAUUSD:15 | 2022 382/0.311/-596.0; 2023 360/0.257/-623.7; 2024 379/0.390/-591.0; 2025 369/0.659/-500.5; 2026_to_holdout 185/0.813/-307.9 | {'exit': 'one_target', 'targets': (3.0,), 'weights': (1.0,), 'breakeven': False, 'trailing_atr': None, 'window': 'all'} | 0.883 | -243.2 | 0 |

## Gate 1 and seed edge

No variant was sent to Gate 1 because the diagnostic does not change or invoke Gate 1; a candidate must first be net-positive after normal costs with PF >= 1.3 and enough trades. The study confirms no seed edge yet: the T-315 seed factors remain hypotheses.
Seed factor groups include market, side, UTC hour/session, stop distance, target distances, result and P&L. Surrounding-bar OHLC context is explicitly marked unavailable when audit timestamps cannot be matched to stored bars.

## Evidence

- Summary JSON: /workspace/state/discovery/t316_revised2_summary.json
- Seed context JSON: /workspace/state/discovery/t316_revised2_seed.json
- This report: /workspace/state/discovery/t316_revised2_report.md

## Review-cycle-1 evidence notes

- Run completed on the ESXi VM at 2026-12-08T18:25Z; 192 variants across eight groups.
- Seed audit rows: 287; seed factor groups: 12; surrounding-bar matches: 0. The available HistData bars did not fall within the bounded 60-minute match window for the audit events, so surrounding-bar context is explicitly unavailable rather than fabricated.
- No variant had 2025+ PF above 1; no PF>1 variant qualified for Gate 1. No broker calls, orders, sealed holdout reads or settings changes occurred.
- The selector was based on 2025-to-holdout net points; that selection period is not a clean out-of-sample result.
- Redacted JSON summary: docs/evidence/t316/summary.json.
