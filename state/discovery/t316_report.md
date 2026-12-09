# T-316 Seed-Variant Study

## Verdict

This is a read-only, paper-only diagnostic study. It tested 120 bounded variants (8 instrument/timeframe groups x 15 variants) with the existing normal costs. No candidate is paper-ready: every best out-of-sample variant remains net-negative and has profit factor below 1. The closest result is NSXUSD 15m (PF 0.984, net -243.53 points), still not a pass.

## Safety and scope

- diagnostic_only: True
- broker_calls: 0
- orders: 0
- sealed_holdout_read: False
- gate1_evaluated: False
- Costs, risk, gates, pause/kill, demo/live settings and trading controls were unchanged.
- Variants use the existing real scale-out/dashboard path plus 1R/2R/3R single-exit comparisons; no promotion was performed.

## Baseline per-year results (real scale-out, normal costs)

| Group | Year | Trades | PF | Net points |
|---|---:|---:|---:|---:|
| NSXUSD:1 | 2022 | 1797 | 0.392 | -7888.63 |
| NSXUSD:1 | 2023 | 1596 | 0.242 | -7090.36 |
| NSXUSD:1 | 2024 | 1806 | 0.367 | -7443.84 |
| NSXUSD:1 | 2025 | 1668 | 0.401 | -8014.03 |
| NSXUSD:1 | 2026_to_holdout | 741 | 0.527 | -3409.59 |
| NSXUSD:3 | 2022 | 967 | 0.512 | -5136.78 |
| NSXUSD:3 | 2023 | 856 | 0.354 | -4616.98 |
| NSXUSD:3 | 2024 | 927 | 0.551 | -3989.83 |
| NSXUSD:3 | 2025 | 918 | 0.669 | -3543.39 |
| NSXUSD:3 | 2026_to_holdout | 422 | 0.687 | -2222.29 |
| NSXUSD:5 | 2022 | 665 | 0.550 | -4489.78 |
| NSXUSD:5 | 2023 | 610 | 0.544 | -2584.88 |
| NSXUSD:5 | 2024 | 711 | 0.591 | -3201.35 |
| NSXUSD:5 | 2025 | 698 | 0.742 | -2424.29 |
| NSXUSD:5 | 2026_to_holdout | 302 | 0.720 | -1554.42 |
| NSXUSD:15 | 2022 | 359 | 0.689 | -2435.98 |
| NSXUSD:15 | 2023 | 324 | 0.986 | -52.42 |
| NSXUSD:15 | 2024 | 352 | 0.966 | -211.45 |
| NSXUSD:15 | 2025 | 373 | 0.920 | -718.81 |
| NSXUSD:15 | 2026_to_holdout | 174 | 0.706 | -1675.22 |
| XAUUSD:1 | 2022 | 1614 | 0.027 | -2635.66 |
| XAUUSD:1 | 2023 | 1514 | 0.025 | -2461.83 |
| XAUUSD:1 | 2024 | 1668 | 0.054 | -2727.10 |
| XAUUSD:1 | 2025 | 1672 | 0.168 | -2838.51 |
| XAUUSD:1 | 2026_to_holdout | 837 | 0.403 | -1523.99 |
| XAUUSD:3 | 2022 | 955 | 0.097 | -1581.99 |
| XAUUSD:3 | 2023 | 834 | 0.081 | -1387.42 |
| XAUUSD:3 | 2024 | 997 | 0.154 | -1670.39 |
| XAUUSD:3 | 2025 | 962 | 0.341 | -1654.06 |
| XAUUSD:3 | 2026_to_holdout | 496 | 0.626 | -756.57 |
| XAUUSD:5 | 2022 | 671 | 0.150 | -1119.87 |
| XAUUSD:5 | 2023 | 643 | 0.125 | -1093.57 |
| XAUUSD:5 | 2024 | 685 | 0.183 | -1207.38 |
| XAUUSD:5 | 2025 | 679 | 0.419 | -1198.76 |
| XAUUSD:5 | 2026_to_holdout | 369 | 0.719 | -575.33 |
| XAUUSD:15 | 2022 | 382 | 0.311 | -595.98 |
| XAUUSD:15 | 2023 | 360 | 0.257 | -623.73 |
| XAUUSD:15 | 2024 | 379 | 0.390 | -591.02 |
| XAUUSD:15 | 2025 | 369 | 0.659 | -500.53 |
| XAUUSD:15 | 2026_to_holdout | 185 | 0.813 | -307.95 |

## Best bounded variant per group (selected on 2025-to-holdout normal-cost net)

| Group | Changed parameters | OOS trades | OOS PF | OOS net points |
|---|---|---:|---:|---:|
| NSXUSD:1 | adx_min=25.0 | 1690 | 0.433 | -8396.96 |
| NSXUSD:3 | adx_min=25.0 | 895 | 0.649 | -4007.44 |
| NSXUSD:5 | target_multiple=2.0 | 1038 | 0.905 | -1470.90 |
| NSXUSD:15 | target_multiple=2.0 | 579 | 0.984 | -243.53 |
| XAUUSD:1 | adx_min=25.0 | 1718 | 0.264 | -3042.64 |
| XAUUSD:3 | adx_min=25.0 | 976 | 0.464 | -1647.69 |
| XAUUSD:5 | swing_lookback=8 | 867 | 0.602 | -1327.54 |
| XAUUSD:15 | max_risk_atr=1.5 | 523 | 0.881 | -265.24 |

## Seed interpretation

- T-315 bootstrap intervals include PF=1 for each account/market group, so the demo seed has no profit distinguishable from zero.
- The stored external-signal audit does not contain complete surrounding-bar/indicator snapshots; therefore this study treats time, market, side, entry, stop and targets as hypotheses, not confirmed shared causal factors.
- The Tai diagnostic port matched 5/31 entries within +/-2 three-minute bars; the first difference was signal_or_refresh.
- No variant was promoted and no broker or live order path was exercised.

## Evidence

- JSON: /workspace/state/discovery/t316_seed_variants_20261208T0935Z.json
- Report: /workspace/state/discovery/t316_report.md
- Progress log: /workspace/state/discovery/t316_run.log

