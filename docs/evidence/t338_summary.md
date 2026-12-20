# T-338 EMA9 × VWAP volume rule study

## Verdict

This is a research-only comparison of the same EMA9/VWAP/relative-volume entries on NSXUSD and QQQ. It does not change the trading path. The holdout (2024–2025) results below are the decision evidence; no parameter or risk setting was applied.

The table reports the backtest’s four exit rules (time, stop 1.0 ATR, stop 1.5 ATR, stop 2.0 ATR, and flip) at both 3-minute and 5-minute bars. Profit factor is computed in ATR units by the module.

## Holdout results (2024–2025)

| Source | TF | Exit rule | Trades | Win rate | Mean ATR | Mean points | Profit factor | Max DD ATR |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| NSXUSD | 3m | time | 165 | 0.521 | 1.104 | 19.4252 | 1.53 | 48.91 |
| NSXUSD | 3m | stop_1atr | 180 | 0.217 | 0.54 | 9.0678 | 1.59 | 16.35 |
| NSXUSD | 3m | stop_1.5atr | 178 | 0.326 | 0.765 | 15.3507 | 1.71 | 19.15 |
| NSXUSD | 3m | stop_2atr | 177 | 0.379 | 1.02 | 20.9948 | 1.84 | 16.73 |
| NSXUSD | 3m | flip | 176 | 0.449 | 0.807 | 13.5991 | 1.41 | 57.32 |
| NSXUSD | 5m | time | 132 | 0.538 | 1.626 | 42.3092 | 1.94 | 36.45 |
| NSXUSD | 5m | stop_1atr | 146 | 0.253 | 1.188 | 19.0311 | 2.41 | 20.36 |
| NSXUSD | 5m | stop_1.5atr | 142 | 0.373 | 1.65 | 39.2616 | 2.64 | 13.09 |
| NSXUSD | 5m | stop_2atr | 141 | 0.44 | 1.717 | 45.4432 | 2.51 | 17.09 |
| NSXUSD | 5m | flip | 139 | 0.482 | 1.511 | 40.3416 | 1.97 | 36.45 |
| QQQ | 3m | time | 213 | 0.446 | 0.387 | -0.0469 | 1.25 | 75.94 |
| QQQ | 3m | stop_1atr | 240 | 0.2 | 0.321 | -0.0152 | 1.39 | 23.49 |
| QQQ | 3m | stop_1.5atr | 237 | 0.3 | 0.38 | -0.0036 | 1.36 | 27.24 |
| QQQ | 3m | stop_2atr | 237 | 0.338 | 0.319 | -0.0649 | 1.25 | 39.87 |
| QQQ | 3m | flip | 225 | 0.418 | 0.28 | -0.1293 | 1.18 | 91.5 |
| QQQ | 5m | time | 159 | 0.465 | 0.294 | -0.1104 | 1.19 | 34.83 |
| QQQ | 5m | stop_1atr | 179 | 0.218 | 0.249 | -0.0634 | 1.3 | 31.96 |
| QQQ | 5m | stop_1.5atr | 175 | 0.274 | 0.128 | -0.1079 | 1.12 | 38.92 |
| QQQ | 5m | stop_2atr | 171 | 0.351 | 0.239 | 0.0509 | 1.19 | 36.07 |
| QQQ | 5m | flip | 167 | 0.419 | 0.192 | -0.2105 | 1.12 | 36.8 |

## All-period versus holdout

| Source | TF | Exit rule | All trades | All PF | Holdout trades | Holdout PF |
|---|---:|---|---:|---:|---:|---:|
| NSXUSD | 3m | time | 565 | 1.59 | 165 | 1.53 |
| NSXUSD | 3m | stop_1atr | 624 | 1.61 | 180 | 1.59 |
| NSXUSD | 3m | stop_1.5atr | 617 | 1.62 | 178 | 1.71 |
| NSXUSD | 3m | stop_2atr | 608 | 1.7 | 177 | 1.84 |
| NSXUSD | 3m | flip | 601 | 1.5 | 176 | 1.41 |
| NSXUSD | 5m | time | 435 | 2.18 | 132 | 1.94 |
| NSXUSD | 5m | stop_1atr | 487 | 2.14 | 146 | 2.41 |
| NSXUSD | 5m | stop_1.5atr | 477 | 2.22 | 142 | 2.64 |
| NSXUSD | 5m | stop_2atr | 472 | 2.05 | 141 | 2.51 |
| NSXUSD | 5m | flip | 464 | 2.09 | 139 | 1.97 |
| QQQ | 3m | time | 693 | 1.07 | 213 | 1.25 |
| QQQ | 3m | stop_1atr | 760 | 1.08 | 240 | 1.39 |
| QQQ | 3m | stop_1.5atr | 754 | 1.08 | 237 | 1.36 |
| QQQ | 3m | stop_2atr | 748 | 1.07 | 237 | 1.25 |
| QQQ | 3m | flip | 729 | 1.07 | 225 | 1.18 |
| QQQ | 5m | time | 505 | 1.3 | 159 | 1.19 |
| QQQ | 5m | stop_1atr | 561 | 1.3 | 179 | 1.3 |
| QQQ | 5m | stop_1.5atr | 554 | 1.18 | 175 | 1.12 |
| QQQ | 5m | stop_2atr | 539 | 1.19 | 171 | 1.19 |
| QQQ | 5m | flip | 530 | 1.26 | 167 | 1.12 |

## Winners versus losers on the holdout

| Source | TF | Rule | Winners | Losers | Losers stopped ≤6 bars | Mean relvol (W/L) | Mean VWAP gap ATR (W/L) | Mean EMA gap ATR (W/L) |
|---|---:|---|---:|---:|---:|---|---|---|
| NSXUSD | 3m | stop_1.5atr | 58 | 120 | 58 | 2.286 / 2.289 | -1.352 / -1.412 | -0.14 / -0.132 |
| NSXUSD | 5m | stop_1.5atr | 53 | 89 | 42 | 2.269 / 2.075 | -1.393 / -1.31 | -0.099 / -0.117 |
| QQQ | 3m | stop_1.5atr | 71 | 166 | 94 | 2.371 / 2.498 | -1.519 / -1.511 | -0.14 / -0.156 |
| QQQ | 5m | stop_1.5atr | 48 | 127 | 65 | 2.182 / 2.44 | -1.262 / -1.471 | -0.092 / -0.129 |

## Per-year and selection/holdout

### NSXUSD 3m

| Segment/year | Trades | Win rate | Mean ATR | Mean points | Profit factor | Max DD ATR |
|---|---:|---:|---:|---:|---:|---:|
| Selection 2020–2023 | 375 | 0.312 | 0.706 | 7.9461 | 1.59 | 36.23 |
| Holdout 2024–2025 | 178 | 0.326 | 0.765 | 15.3507 | 1.71 | 19.15 |
| 2020 | 116 | 0.276 | 0.607 | 5.8536 | 1.48 | 32.27 |
| 2021 | 111 | 0.333 | 0.644 | 10.6145 | 1.54 | 24.02 |
| 2022 | 87 | 0.322 | 0.88 | 10.3195 | 1.81 | 13.72 |
| 2023 | 61 | 0.328 | 0.756 | 3.6846 | 1.65 | 13.62 |
| 2024 | 85 | 0.329 | 1.145 | 20.6912 | 2.09 | 19.15 |
| 2025 | 93 | 0.323 | 0.417 | 10.4696 | 1.38 | 16.91 |
| 2026 | 64 | 0.328 | 0.566 | 29.2634 | 1.53 | 11.34 |

### NSXUSD 5m

| Segment/year | Trades | Win rate | Mean ATR | Mean points | Profit factor | Max DD ATR |
|---|---:|---:|---:|---:|---:|---:|
| Selection 2020–2023 | 282 | 0.397 | 0.916 | 17.898 | 1.97 | 22.49 |
| Holdout 2024–2025 | 142 | 0.373 | 1.65 | 39.2616 | 2.64 | 13.09 |
| 2020 | 72 | 0.347 | 0.322 | 8.0761 | 1.3 | 13.93 |
| 2021 | 85 | 0.412 | 0.927 | 21.4743 | 2.08 | 10.37 |
| 2022 | 70 | 0.414 | 1.021 | 23.1386 | 2.12 | 13.31 |
| 2023 | 55 | 0.418 | 1.544 | 18.5587 | 2.68 | 12.89 |
| 2024 | 68 | 0.382 | 2.505 | 49.2556 | 3.52 | 9.96 |
| 2025 | 74 | 0.365 | 0.864 | 30.0779 | 1.84 | 13.09 |
| 2026 | 53 | 0.396 | 1.222 | 47.1874 | 2.35 | 8.31 |

### QQQ 3m

| Segment/year | Trades | Win rate | Mean ATR | Mean points | Profit factor | Max DD ATR |
|---|---:|---:|---:|---:|---:|---:|
| Selection 2020–2023 | 419 | 0.263 | -0.092 | -0.0596 | 0.92 | 72.58 |
| Holdout 2024–2025 | 237 | 0.3 | 0.38 | -0.0036 | 1.36 | 27.24 |
| 2020 | 111 | 0.207 | -0.378 | -0.1411 | 0.68 | 43.88 |
| 2021 | 110 | 0.3 | 0.35 | 0.1041 | 1.32 | 34.59 |
| 2022 | 91 | 0.297 | -0.11 | -0.0038 | 0.89 | 32.02 |
| 2023 | 107 | 0.252 | -0.233 | -0.191 | 0.79 | 57.16 |
| 2024 | 110 | 0.336 | 0.919 | 0.1824 | 1.93 | 19.69 |
| 2025 | 127 | 0.268 | -0.087 | -0.1648 | 0.92 | 27.24 |
| 2026 | 98 | 0.357 | 0.136 | 0.165 | 1.14 | 19.66 |

### QQQ 5m

| Segment/year | Trades | Win rate | Mean ATR | Mean points | Profit factor | Max DD ATR |
|---|---:|---:|---:|---:|---:|---:|
| Selection 2020–2023 | 310 | 0.323 | 0.126 | 0.1333 | 1.12 | 49.77 |
| Holdout 2024–2025 | 175 | 0.274 | 0.128 | -0.1079 | 1.12 | 38.92 |
| 2020 | 80 | 0.287 | -0.095 | 0.0815 | 0.91 | 23.55 |
| 2021 | 89 | 0.371 | 0.608 | 0.4149 | 1.66 | 12.49 |
| 2022 | 62 | 0.355 | 0.233 | 0.3092 | 1.26 | 17.59 |
| 2023 | 79 | 0.278 | -0.277 | -0.2695 | 0.75 | 33.12 |
| 2024 | 86 | 0.291 | 0.651 | 0.2109 | 1.62 | 13.78 |
| 2025 | 89 | 0.258 | -0.378 | -0.416 | 0.67 | 38.92 |
| 2026 | 69 | 0.42 | 0.541 | 0.7606 | 1.66 | 10.05 |

## Evidence files

- `docs/evidence/t338_NSXUSD_3m.json`
- `docs/evidence/t338_NSXUSD_5m.json`
- `docs/evidence/t338_QQQ_3m.json`
- `docs/evidence/t338_QQQ_5m.json`
- `docs/evidence/t338_trades_NSXUSD_3m_holdout.json` (holdout trade list)
- `docs/evidence/t338_trades_NSXUSD_5m_holdout.json` (holdout trade list)
- `docs/evidence/t338_trades_QQQ_3m_holdout.json` (holdout trade list)
- `docs/evidence/t338_trades_QQQ_5m_holdout.json` (holdout trade list)

No live/demo trading controls, risk limits, gates, pause/kill settings, or broker credentials were changed.

## T-339 clarifications (V-835)

### Plain-English verdict

The index proxy (NSXUSD) is the only consistent positive result: its 2024–2025 holdout is positive across every exit rule and is strongest at 5m with the 1.5 ATR stop (profit factor 2.64 at lab cost and 2.49 under stress cost). QQQ is not a deployable confirmation: its raw price-point mean is negative for most rows even where ATR-normalized mean is positive, and its profit factors are only modest (1.09–1.39 under stress). This remains research evidence only; no rule or parameter was applied.

### Why QQQ mean ATR can be positive while mean points are negative

`mean_points` is the arithmetic mean of raw price-point P&L. `mean_atr` is the arithmetic mean of each trade's ATR-normalized P&L (`pnl_points / ATR`), after the per-source cost is subtracted. Because every trade has a different ATR, averaging the ratios is not the same as dividing the average points by an average ATR. A small number of low-ATR positive trades can lift mean ATR while the raw point average remains negative. This is a unit/normalization difference, not a hidden profit.

For the 2024–2025 `stop_1.5atr` holdout: QQQ 3m lab is mean ATR **0.380** versus mean points **-0.0036** (stress **0.344** / **-0.0236**); QQQ 5m lab is **0.128** versus **-0.1079** (stress **0.099** / **-0.1279**). The raw-point result should be used when asking whether the QQQ proxy made money.

### Cost treatment

The simulator computes `pnl_points = side * (exit - entry) - cost`, then `pnl_atr = pnl_points / ATR`. Profit factor, mean ATR and drawdown use the post-cost `pnl_atr`. Lab/stress costs are **4/6 points for NSXUSD** and **0.02/0.04 points for QQQ**. The JSON `costs.lab` and `costs.stress` blocks therefore include the stated spread/slippage assumptions; they are not zero-cost results.

### Holdout loss by New York signal hour (`stop_1.5atr`)

Counts are `losses / trades`; mean values are post-cost P&L per trade. Negative mean ATR hours are the weakest, but counts alone are not a causal filter.

| Source | TF | 09 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NSXUSD | 3m | 23/32 (-0.323) | 35/45 (-0.01) | 11/25 (+1.46) | 17/28 (+0.947) | 11/16 (+0.451) | 15/22 (+3.812) | 8/10 (-0.72) |
| NSXUSD | 5m | 11/15 (+0.98) | 26/43 (+2.135) | 9/22 (+1.462) | 18/28 (+0.358) | 7/9 (+2.403) | 14/19 (+3.457) | 4/6 (-0.288) |
| QQQ | 3m | 30/44 (-0.013) | 41/54 (-0.452) | 19/33 (+1.1) | 23/33 (-0.019) | 20/28 (+1.8) | 19/27 (+1.621) | 14/18 (-0.826) |
| QQQ | 5m | 9/11 (-0.929) | 38/55 (-0.114) | 15/31 (+0.679) | 16/20 (-0.507) | 19/24 (+1.224) | 15/17 (+1.3) | 15/17 (-1.384) |

Hour labels use New York time from the simulator. This table is descriptive only; it does not authorize a time filter or any live/demo change.
