# T-418 corrected VWAP 3m/5m tables

Research-only evidence from the ESXi research workspace using 1-minute NSXUSD bars with Alpaca volume. Train window: 2020-2023; holdout: 2024-2025; 24 variants and 100 matched random controls. No broker, alert, order, gate, risk, pause, kill, demo/live, or spend settings were changed.

| timeframe | bars | signals | variant | holdout trades | mean R | PF | max DD (R) | win rate | random-control mean / min / max |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| 3m | 668,512 | 564 | flip_6 + cost_x1 | 180 | 0.0612 | 1.1274 | 14.5407 | 45.56% | -0.1630 / -0.3279 / 0.0205 |
| 3m | 668,512 | 564 | stop_1.0atr + cost_x1 | 180 | 0.0826 | 1.1224 | 19.4434 | 39.44% | -0.2408 / -0.4529 / 0.0343 |
| 3m | 668,512 | 564 | stop_1.5atr + cost_x1 | 180 | 0.0572 | 1.1182 | 14.6979 | 43.89% | -0.1629 / -0.3273 / 0.0205 |
| 5m | 400,913 | 434 | flip_6 + cost_x1 | 146 | 0.3409 | 1.8481 | 7.1388 | 50.00% | -0.1089 / -0.2751 / 0.1362 |
| 5m | 400,913 | 434 | stop_1.0atr + cost_x1 | 146 | 0.2778 | 1.4575 | 14.8284 | 40.41% | -0.1647 / -0.4230 / 0.1438 |
| 5m | 400,913 | 434 | stop_1.5atr + cost_x1 | 145 | 0.3577 | 1.8968 | 7.1388 | 50.34% | -0.1107 / -0.3247 / 0.1863 |

The 5m holdout is materially stronger than the 3m result, but this is not production validation: sample sizes are limited and the outputs remain research-only. The first disposable run accidentally retained a 15m interval and was discarded; the JSON evidence here is from the corrected 3m/5m computation.
