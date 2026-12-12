# T-325 exit study (review-cycle 1 rerun)

Run: 2026-12-12 UTC. Source tree commit: cbb6b9eb13b57213f64ae0a6fe0a29e85ebc39be (branch fix source; t323_events(grid=False)). Command: python /app/scripts/research/t325_exit_study.py --t323-dir /workspace/state/discovery/t323 --out-dir /workspace/state/discovery/t325-exit --source-commit cbb6b9eb13b57213f64ae0a6fe0a29e85ebc39be.

This is read-only research on preserved T-323 surviving/tentative rows. No config, gate, risk, spend cap, pause/kill, broker, demo/live or deployment setting changed. The run used a throwaway container with read-only lake/holdout mounts, no credentials and no network.

Rules: S1 and S2 are flip-or-stop (stop is checked first on the same bar; S1 is armed at entry, S2 from the next bar); flip is also reported alone. Time exits have no stop-loss and close at entry_index + ceil(minutes/timeframe) - 1; therefore 108 minutes is 36 bars on 3m and 22 bars (110 minutes) on 5m, 54 minutes is 11 bars on 5m, and 18 minutes is 6 bars on 3m. Excursions use the same inclusive window.

Eligibility is selected once from the lower-cost run and held fixed for the higher-cost run. Rows are never combined across concepts, directions or sessions. Selection (2020-2023) chooses the exit; that same exit is shown on holdout (2024-2025).

## NSXUSD 3m (history candles: 668762)
### Cost 4 (eligible keys: 4)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 2556 | -7945.59 | 0.6362 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 2472 | -10057.212 | 0.4644 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 2070 | -8579.578 | 0.6517 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1877 | -5790.706 | 0.623 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 2556 | -7959.299 | 0.5428 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 2472 | -9548.6347 | 0.3873 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 2070 | -6506.1191 | 0.6313 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1877 | -6320.8976 | 0.5092 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 2556 | -7864.377 | 0.5026 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 2472 | -10260.658 | 0.2985 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 2070 | -7576.968 | 0.541 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1877 | -7122.332 | 0.3973 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 2556 | -10675.0102 | 0.2555 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 2472 | -11381.2507 | 0.1544 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 2070 | -9075.0828 | 0.3553 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1877 | -8247.464 | 0.208 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 2556 | -9324.8303 | 0.4325 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 2472 | -10481.2854 | 0.3019 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 2070 | -7823.1885 | 0.5338 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1877 | -7569.5452 | 0.3736 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 2556 | 3194.181 | 1.0742 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 2472 | -2553.018 | 0.9204 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 2070 | 4262.089 | 1.0848 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1877 | -4424.568 | 0.8678 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 2556 | -7879.286 | 0.6593 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 2472 | -10033.315 | 0.4948 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 2070 | -6373.766 | 0.7495 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1877 | -6242.956 | 0.6259 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 2556 | -5336.789 | 0.8202 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 2472 | -8325.35 | 0.6579 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 2070 | -5476.587 | 0.8423 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1877 | -5834.852 | 0.7381 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 2556 | -4047.855 | 0.884 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 2472 | -8233.336 | 0.7038 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 2070 | -3266.068 | 0.9188 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1877 | -4457.65 | 0.821 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 1339 | -4364.714 | 0.6346 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 1207 | -5259.978 | 0.4448 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 1050 | -4343.522 | 0.6706 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 999 | -3145.236 | 0.6236 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 1339 | -3938.8952 | 0.6022 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 1207 | -4856.7362 | 0.4082 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 1050 | -3013.9783 | 0.697 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 999 | -3531.882 | 0.5216 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 1339 | -4218.007 | 0.4906 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 1207 | -5030.354 | 0.2933 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 1050 | -4201.456 | 0.5124 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 999 | -3550.54 | 0.4278 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 1339 | -4937.6665 | 0.3666 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 1207 | -5499.5224 | 0.2071 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 1050 | -4058.217 | 0.4684 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 999 | -4083.7955 | 0.2858 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 1339 | -4101.5269 | 0.5642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 1207 | -5056.3659 | 0.374 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 1050 | -3430.413 | 0.6454 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 999 | -3808.3569 | 0.4588 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 1339 | 3239.58 | 1.1469 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 1207 | -1240.406 | 0.9197 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 1050 | 2312.33 | 1.0944 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 999 | -3121.598 | 0.8259 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 1339 | -3755.878 | 0.6814 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 1207 | -5036.411 | 0.4839 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 1050 | -3139.497 | 0.7549 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 999 | -3417.41 | 0.6156 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 1339 | -2044.85 | 0.866 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 1207 | -4058.832 | 0.6558 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 1050 | -3046.323 | 0.8311 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 999 | -3131.882 | 0.7324 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 1339 | -800.291 | 0.9554 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 1207 | -4058.024 | 0.6979 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 1050 | -1870.908 | 0.9086 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 999 | -2214.656 | 0.8276 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 46 | 513.509 | 2.1186 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 54 | 490.666 | 1.8812 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 46 | 575.824 | 1.7126 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 39 | -283.196 | 0.4791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 46 | 606.5638 | 2.8951 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 54 | 574.8011 | 2.3674 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 46 | 167.525 | 1.2397 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 39 | -122.6045 | 0.6667 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 46 | -8.939 | 0.9653 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 54 | 169.418 | 1.5248 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 46 | 62.8 | 1.1353 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 39 | -73.054 | 0.7216 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 46 | -3.1431 | 0.9834 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 54 | -178.1476 | 0.4229 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 46 | -353.7236 | 0.376 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 39 | -245.8132 | 0.1923 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 46 | 50.0754 | 1.1799 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 54 | -43.7078 | 0.8731 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 46 | -374.35 | 0.4438 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 39 | -161.9614 | 0.4821 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 46 | 469.579 | 1.9101 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 54 | 392.488 | 1.5124 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 46 | 1295.506 | 2.1179 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 39 | 6.968 | 1.0102 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 46 | 209.219 | 1.8198 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 54 | 202.008 | 1.5911 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 46 | -310.95 | 0.6414 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 39 | 152.064 | 1.471 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 46 | 217.829 | 1.6024 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 54 | 271.586 | 1.8397 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 46 | 141.882 | 1.1649 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 39 | 140.288 | 1.272 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 46 | 504.869 | 2.2856 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 54 | 349.508 | 1.7618 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 46 | 618.584 | 1.6999 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 39 | 68.614 | 1.153 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2020 | 43 | 456.689 | 2.0138 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2021 | 48 | 496.892 | 1.9459 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2022 | 43 | 607.454 | 1.7823 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2023 | 34 | -297.466 | 0.4232 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2020 | 43 | 546.5505 | 2.7369 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2021 | 48 | 577.0221 | 2.4687 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2022 | 43 | 205.4874 | 1.3109 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2023 | 34 | -130.3779 | 0.6118 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2020 | 43 | -42.419 | 0.8271 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2021 | 48 | 158.676 | 1.5146 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2022 | 43 | 77.83 | 1.1732 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2023 | 34 | -92.742 | 0.6134 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 43 | -5.5448 | 0.9698 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 48 | -171.0576 | 0.4019 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 43 | -303.9129 | 0.4122 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 34 | -218.5329 | 0.2047 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 43 | 31.8654 | 1.1167 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 48 | -37.3085 | 0.8809 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 43 | -324.5393 | 0.4793 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 34 | -144.9561 | 0.4881 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 43 | 409.179 | 1.8009 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 48 | 377.822 | 1.5096 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 43 | 1349.976 | 2.2224 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 34 | 5.358 | 1.0084 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 43 | 150.789 | 1.6016 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 48 | 198.262 | 1.6201 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 43 | -300.65 | 0.6441 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 34 | 140.394 | 1.48 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 43 | 153.439 | 1.4311 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 48 | 259.63 | 1.8754 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 43 | 200.012 | 1.2493 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 34 | 135.848 | 1.2911 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 43 | 444.469 | 2.1465 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 48 | 334.842 | 1.7712 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 43 | 673.054 | 1.8115 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 34 | 67.004 | 1.1664 |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 2228 | -6474.65 | 0.6807 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 2304 | -6126.188 | 0.749 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 2228 | -7275.0152 | 0.5587 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 2304 | -8038.5675 | 0.5817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 2228 | -7316.099 | 0.5049 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 2304 | -5892.421 | 0.6523 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 2228 | -10138.5344 | 0.243 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 2304 | -10068.5853 | 0.3553 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 2228 | -8929.7596 | 0.4191 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 2304 | -8354.4721 | 0.5415 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 2228 | 1801.898 | 1.0427 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 2304 | -2751.485 | 0.9539 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 2228 | -7267.815 | 0.6719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 2304 | -6985.288 | 0.7531 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 2228 | -4780.433 | 0.8321 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 2304 | -6506.405 | 0.8297 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 2228 | -3821.743 | 0.8875 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 2304 | -7077.853 | 0.8506 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 1140 | -2962.693 | 0.7191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 1137 | -3291.038 | 0.7426 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 1140 | -3747.0456 | 0.597 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 1137 | -4246.7589 | 0.6064 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 1140 | -3453.871 | 0.5375 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 1137 | -2334.24 | 0.7262 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 1140 | -5334.8892 | 0.2948 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 1137 | -5244.648 | 0.4017 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 1140 | -4788.1179 | 0.4654 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 1137 | -3986.1228 | 0.6157 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 1140 | 2123.108 | 1.1026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 1137 | -685.403 | 0.9775 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 1140 | -3772.665 | 0.6616 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 1137 | -2844.914 | 0.7938 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 1140 | -2409.024 | 0.8307 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 1137 | -3244.586 | 0.8333 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 1140 | -1228.012 | 0.9273 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 1137 | -2435.123 | 0.8984 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 75 | 820.205 | 2.0937 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 30 | -268.807 | 0.4444 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 75 | 358.0589 | 1.5459 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 30 | -278.0217 | 0.2784 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 75 | 408.872 | 1.9172 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 30 | -240.579 | 0 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 75 | -282.0324 | 0.4236 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 30 | -116.3121 | 0.4785 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 75 | -100.1049 | 0.8182 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 30 | -230.723 | 0.2908 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 75 | 1312.905 | 2.8503 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 30 | 234.186 | 1.6135 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 75 | 331.814 | 1.5952 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 30 | -176.637 | 0.3944 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 75 | 699.652 | 2.1343 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 30 | -133.04 | 0.6111 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 75 | 818.001 | 2.11 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 30 | -66.765 | 0.8559 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2024 | 66 | 786.654 | 2.0917 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2025 | 28 | -242.727 | 0.4698 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2024 | 66 | 326.8131 | 1.5236 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2025 | 28 | -255.9815 | 0.2953 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2024 | 66 | 372.445 | 1.8883 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2025 | 28 | -230.677 | 0 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 66 | -261.8652 | 0.4295 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 28 | -116.6876 | 0.4603 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 66 | -87.7674 | 0.8283 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 28 | -208.6828 | 0.312 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 66 | 1290.479 | 2.9289 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 28 | 254.869 | 1.7064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 66 | 312.63 | 1.581 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 28 | -141.536 | 0.4484 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 66 | 658.069 | 2.1157 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 28 | -116.637 | 0.6419 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 66 | 795.175 | 2.1411 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 28 | -46.082 | 0.8958 |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|
| selection | 1 | 2020 | 36 | 3984 | 1.6819/1.3649/3.3868 | 1.7244/1.1762/3.7555 |
| selection | 1 | 2020 | 108 | 3984 | 3.0101/2.3006/6.444 | 2.9095/1.9456/6.635 |
| selection | 1 | 2021 | 36 | 3781 | 1.5779/1.1733/3.3232 | 1.6476/1.1803/3.5696 |
| selection | 1 | 2021 | 108 | 3781 | 2.6345/2.0405/5.8341 | 2.6227/1.8621/5.8942 |
| selection | 1 | 2022 | 36 | 3209 | 1.7104/1.3938/3.6263 | 1.6599/1.1032/3.4651 |
| selection | 1 | 2022 | 108 | 3209 | 2.991/2.3022/6.4183 | 2.5968/1.6381/5.463 |
| selection | 1 | 2023 | 36 | 2949 | 1.6316/1.2223/3.4977 | 1.5601/0.9772/3.5622 |
| selection | 1 | 2023 | 108 | 2949 | 2.5978/1.8645/5.5177 | 2.469/1.4534/6.022 |
| holdout | 1 | 2024 | 36 | 3509 | 1.5887/1.2259/3.4068 | 1.5862/1.1177/3.6213 |
| holdout | 1 | 2024 | 108 | 3509 | 2.6251/1.9028/5.8836 | 2.5256/1.6635/5.752 |
| holdout | 1 | 2025 | 36 | 3499 | 1.5588/1.1736/3.1824 | 1.7263/1.241/3.7404 |
| holdout | 1 | 2025 | 108 | 3499 | 2.5674/1.8828/5.4171 | 2.9405/1.9309/6.3454 |

### Cost 6 (eligible keys: 4)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 2556 | -13057.59 | 0.493 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 2472 | -15001.212 | 0.3416 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 2070 | -12719.578 | 0.5412 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1877 | -9544.706 | 0.4776 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 2556 | -13071.299 | 0.398 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 2472 | -14492.6347 | 0.2716 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 2070 | -10646.1191 | 0.4948 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1877 | -10074.8976 | 0.3734 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 2556 | -12976.377 | 0.3608 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 2472 | -15204.658 | 0.2034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 2070 | -11716.968 | 0.4163 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1877 | -10876.332 | 0.2838 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 2556 | -15787.0102 | 0.1471 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 2472 | -16325.2507 | 0.0768 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 2070 | -13215.0828 | 0.2268 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1877 | -12001.464 | 0.1049 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 2556 | -14436.8303 | 0.2924 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 2472 | -15425.2854 | 0.1898 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 2070 | -11963.1885 | 0.3975 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1877 | -11323.5452 | 0.2433 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 2556 | -1917.819 | 0.958 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 2472 | -7497.018 | 0.7845 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 2070 | 122.089 | 1.0023 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1877 | -8178.568 | 0.7701 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 2556 | -12991.286 | 0.5057 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 2472 | -14977.315 | 0.3539 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 2070 | -10513.766 | 0.6219 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1877 | -9996.956 | 0.476 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 2556 | -10448.789 | 0.6797 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 2472 | -13269.35 | 0.5151 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 2070 | -9616.587 | 0.7397 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1877 | -9588.852 | 0.6072 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 2556 | -9159.855 | 0.7572 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 2472 | -13177.336 | 0.5711 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 2070 | -7406.068 | 0.8252 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1877 | -8211.65 | 0.6961 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 1339 | -7042.714 | 0.496 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 1207 | -7673.978 | 0.3282 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 1050 | -6443.522 | 0.5623 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 999 | -5143.236 | 0.4797 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 1339 | -6616.8952 | 0.4525 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 1207 | -7270.7362 | 0.2909 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 1050 | -5113.9783 | 0.5596 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 999 | -5529.882 | 0.388 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 1339 | -6896.007 | 0.3529 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 1207 | -7444.354 | 0.1987 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 1050 | -6301.456 | 0.3963 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 999 | -5548.54 | 0.3055 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 1339 | -7615.6665 | 0.222 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 1207 | -7913.5224 | 0.1067 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 1050 | -6158.217 | 0.3128 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 999 | -6081.7955 | 0.1526 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 1339 | -6779.5269 | 0.4026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 1207 | -7470.3659 | 0.2465 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 1050 | -5530.413 | 0.5023 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 999 | -5806.3569 | 0.3137 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 1339 | 561.58 | 1.024 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 1207 | -3654.406 | 0.7822 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 1050 | 212.33 | 1.0083 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 999 | -5119.598 | 0.7313 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 1339 | -6433.878 | 0.5223 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 1207 | -7450.411 | 0.3466 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 1050 | -5239.497 | 0.6258 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 999 | -5415.41 | 0.4674 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 1339 | -4722.85 | 0.7191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 1207 | -6472.832 | 0.512 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 1050 | -5146.323 | 0.7314 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 999 | -5129.882 | 0.6006 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 1339 | -3478.291 | 0.8209 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 1207 | -6472.024 | 0.5642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 1050 | -3970.908 | 0.8158 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 999 | -4212.656 | 0.6983 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 46 | 421.509 | 1.8028 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 54 | 382.666 | 1.6066 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 46 | 483.824 | 1.5473 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 39 | -361.196 | 0.3977 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 46 | 514.5638 | 2.3259 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 54 | 466.8011 | 1.9405 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 46 | 75.525 | 1.0965 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 39 | -200.6045 | 0.5312 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 46 | -100.939 | 0.7013 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 54 | 61.418 | 1.148 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 46 | -29.2 | 0.9469 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 39 | -151.054 | 0.5344 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 46 | -95.1431 | 0.6089 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 54 | -286.1476 | 0.2356 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 46 | -445.7236 | 0.3023 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 39 | -323.8132 | 0.0931 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 46 | -41.9246 | 0.8768 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 54 | -151.7078 | 0.6255 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 46 | -466.35 | 0.3791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 39 | -239.9614 | 0.3283 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 46 | 377.579 | 1.6738 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 54 | 284.488 | 1.3486 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 46 | 1203.506 | 2.0005 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 39 | -71.032 | 0.9015 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 46 | 117.219 | 1.3883 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 54 | 94.008 | 1.2385 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 46 | -402.95 | 0.563 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 39 | 74.064 | 1.2019 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 46 | 125.829 | 1.3102 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 54 | 163.586 | 1.449 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 46 | 49.882 | 1.0543 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 39 | 62.288 | 1.1111 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 46 | 412.869 | 1.9446 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 54 | 241.508 | 1.4811 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 46 | 526.584 | 1.5663 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 39 | -9.386 | 0.9809 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2020 | 43 | 370.689 | 1.7205 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2021 | 48 | 400.892 | 1.6779 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2022 | 43 | 521.454 | 1.616 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2023 | 34 | -365.466 | 0.3539 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2020 | 43 | 460.5505 | 2.2098 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2021 | 48 | 481.0221 | 2.0437 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2022 | 43 | 119.4874 | 1.1617 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2023 | 34 | -198.3779 | 0.4886 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2020 | 43 | -128.419 | 0.6003 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2021 | 48 | 62.676 | 1.1597 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2022 | 43 | -8.17 | 0.9846 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2023 | 34 | -160.742 | 0.4567 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 43 | -91.5448 | 0.6104 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 48 | -267.0576 | 0.2269 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 43 | -389.9129 | 0.3313 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 34 | -286.5329 | 0.1039 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 43 | -54.1346 | 0.8373 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 48 | -133.3085 | 0.6353 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 43 | -410.5393 | 0.4095 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 34 | -212.9561 | 0.338 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 43 | 323.179 | 1.584 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 48 | 281.822 | 1.3584 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 43 | 1263.976 | 2.1064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 34 | -62.642 | 0.9064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 43 | 64.789 | 1.2194 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 48 | 102.262 | 1.2793 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 43 | -386.65 | 0.5686 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 34 | 72.394 | 1.2177 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 43 | 67.439 | 1.1695 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 48 | 163.63 | 1.4936 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 43 | 114.012 | 1.1335 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 34 | 67.848 | 1.1342 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 43 | 358.469 | 1.8335 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 48 | 238.842 | 1.5058 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 43 | 587.054 | 1.6752 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 34 | -0.996 | 0.9977 |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 2228 | -10930.65 | 0.5393 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 2304 | -10734.188 | 0.6165 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 2228 | -11731.0152 | 0.4212 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 2304 | -12646.5675 | 0.4532 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 2228 | -11772.099 | 0.3719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 2304 | -10500.421 | 0.5002 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 2228 | -14594.5344 | 0.1357 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 2304 | -14676.5853 | 0.2338 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 2228 | -13385.7596 | 0.2872 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 2304 | -12962.4721 | 0.4044 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 2228 | -2654.102 | 0.9404 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 2304 | -7359.485 | 0.8817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 2228 | -11723.815 | 0.5284 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 2304 | -11593.288 | 0.6273 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 2228 | -9236.433 | 0.7018 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 2304 | -11114.405 | 0.7281 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 2228 | -8277.743 | 0.7728 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 2304 | -11685.853 | 0.7661 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 1140 | -5242.693 | 0.5731 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 1137 | -5565.038 | 0.6162 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 1140 | -6027.0456 | 0.461 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 1137 | -6520.7589 | 0.4845 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 1140 | -5733.871 | 0.397 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 1137 | -4608.24 | 0.5621 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 1140 | -7614.8892 | 0.1746 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 1137 | -7518.648 | 0.2758 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 1140 | -7068.1179 | 0.3351 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 1137 | -6260.1228 | 0.4792 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 1140 | -156.892 | 0.9928 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 1137 | -2959.403 | 0.9065 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 1140 | -6052.665 | 0.5186 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 1137 | -5118.914 | 0.663 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 1140 | -4689.024 | 0.6984 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 1137 | -5518.586 | 0.7345 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 1140 | -3508.012 | 0.8065 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 1137 | -4709.123 | 0.8135 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 75 | 670.205 | 1.7941 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 30 | -328.807 | 0.3909 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 75 | 208.0589 | 1.2724 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 30 | -338.0217 | 0.2375 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 75 | 258.872 | 1.4592 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 30 | -300.579 | 0 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 75 | -432.0324 | 0.2724 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 30 | -176.3121 | 0.3194 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 75 | -250.1049 | 0.6142 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 30 | -290.723 | 0.2255 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 75 | 1162.905 | 2.5072 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 30 | 174.186 | 1.4193 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 75 | 181.814 | 1.2876 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 30 | -236.637 | 0.2791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 75 | 549.652 | 1.7945 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 30 | -193.04 | 0.4891 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 75 | 668.001 | 1.8299 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 30 | -126.765 | 0.747 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2024 | 66 | 654.654 | 1.8117 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2025 | 28 | -298.727 | 0.414 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2024 | 66 | 194.8131 | 1.269 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2025 | 28 | -311.9815 | 0.2523 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2024 | 66 | 240.445 | 1.4543 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2025 | 28 | -286.677 | 0 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 66 | -393.8652 | 0.284 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 28 | -172.6876 | 0.3098 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 66 | -219.7674 | 0.6305 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 28 | -264.6828 | 0.2423 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 66 | 1158.479 | 2.6022 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 28 | 198.869 | 1.5089 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 66 | 180.63 | 1.2988 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 28 | -197.536 | 0.3168 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 66 | 526.069 | 1.801 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 28 | -172.637 | 0.517 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 66 | 663.175 | 1.8763 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 28 | -102.082 | 0.7857 |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|
| selection | 1 | 2020 | 36 | 3984 | 1.6819/1.3649/3.3868 | 1.7244/1.1762/3.7555 |
| selection | 1 | 2020 | 108 | 3984 | 3.0101/2.3006/6.444 | 2.9095/1.9456/6.635 |
| selection | 1 | 2021 | 36 | 3781 | 1.5779/1.1733/3.3232 | 1.6476/1.1803/3.5696 |
| selection | 1 | 2021 | 108 | 3781 | 2.6345/2.0405/5.8341 | 2.6227/1.8621/5.8942 |
| selection | 1 | 2022 | 36 | 3209 | 1.7104/1.3938/3.6263 | 1.6599/1.1032/3.4651 |
| selection | 1 | 2022 | 108 | 3209 | 2.991/2.3022/6.4183 | 2.5968/1.6381/5.463 |
| selection | 1 | 2023 | 36 | 2949 | 1.6316/1.2223/3.4977 | 1.5601/0.9772/3.5622 |
| selection | 1 | 2023 | 108 | 2949 | 2.5978/1.8645/5.5177 | 2.469/1.4534/6.022 |
| holdout | 1 | 2024 | 36 | 3509 | 1.5887/1.2259/3.4068 | 1.5862/1.1177/3.6213 |
| holdout | 1 | 2024 | 108 | 3509 | 2.6251/1.9028/5.8836 | 2.5256/1.6635/5.752 |
| holdout | 1 | 2025 | 36 | 3499 | 1.5588/1.1736/3.1824 | 1.7263/1.241/3.7404 |
| holdout | 1 | 2025 | 108 | 3499 | 2.5674/1.8828/5.4171 | 2.9405/1.9309/6.3454 |

## NSXUSD 5m (history candles: 401163)
### Cost 4 (eligible keys: 5)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2020 | 96 | -1073.234 | 0.1931 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2021 | 104 | -241.72 | 0.7436 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2022 | 101 | -84.306 | 0.9355 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2023 | 108 | -181.462 | 0.8175 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2020 | 96 | -780.5677 | 0.2194 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2021 | 104 | -173.1775 | 0.7717 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2022 | 101 | -273.5726 | 0.729 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2023 | 108 | -314.0653 | 0.596 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2020 | 96 | -604.491 | 0.1936 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2021 | 104 | -52.886 | 0.9139 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2022 | 101 | -403.538 | 0.3917 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2023 | 108 | -191.492 | 0.6643 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2020 | 96 | -609.6007 | 0.1817 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2021 | 104 | -405.054 | 0.2057 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2022 | 101 | -411.53 | 0.332 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2023 | 108 | -571.0442 | 0.0514 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2020 | 96 | -611.9375 | 0.2737 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2021 | 104 | -328.5282 | 0.4362 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2022 | 101 | -448.0931 | 0.4458 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2023 | 108 | -616.6538 | 0.1097 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2020 | 96 | -400.234 | 0.7649 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2021 | 104 | -239.97 | 0.7656 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2022 | 101 | 466.682 | 1.2679 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2023 | 108 | -247.718 | 0.7736 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2020 | 96 | -459.004 | 0.4984 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2021 | 104 | -290.15 | 0.4679 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2022 | 101 | -423.358 | 0.507 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2023 | 108 | -582.094 | 0.1803 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2020 | 96 | -489.904 | 0.594 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2021 | 104 | -109.828 | 0.8189 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2022 | 101 | 118.432 | 1.1334 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2023 | 108 | -523.36 | 0.3892 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2020 | 96 | -822.534 | 0.4657 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2021 | 104 | -146.812 | 0.7877 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2022 | 101 | 245.444 | 1.2502 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2023 | 108 | -373.646 | 0.5403 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2020 | 117 | 1018.085 | 1.4082 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2021 | 126 | 80.636 | 1.0296 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2022 | 187 | -1434.454 | 0.6865 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2023 | 114 | 526.824 | 1.2607 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2020 | 117 | 1423.4958 | 1.8466 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2021 | 126 | 87.3843 | 1.0476 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2022 | 187 | -813.6722 | 0.7571 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2023 | 114 | 604.0841 | 1.3955 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2020 | 117 | 646.168 | 1.4663 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2021 | 126 | -113.264 | 0.9226 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2022 | 187 | -1049.59 | 0.5869 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2023 | 114 | 110.876 | 1.0984 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2020 | 117 | -732.6407 | 0.426 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2021 | 126 | -851.8089 | 0.4414 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2022 | 187 | -547.1537 | 0.771 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2023 | 114 | -556.6668 | 0.5242 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2020 | 117 | -600.9964 | 0.6042 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2021 | 126 | -474.9703 | 0.7231 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2022 | 187 | -860.1733 | 0.7344 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2023 | 114 | -349.3066 | 0.7483 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2020 | 117 | -182.952 | 0.9549 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2021 | 126 | -767.318 | 0.8195 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2022 | 187 | 604.108 | 1.0754 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2023 | 114 | -870.946 | 0.7753 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2020 | 117 | -1210.603 | 0.4996 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2021 | 126 | -710.094 | 0.6912 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2022 | 187 | -991.012 | 0.7435 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2023 | 114 | -522.216 | 0.7105 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2020 | 117 | -755.008 | 0.7367 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2021 | 126 | -728.672 | 0.7523 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2022 | 187 | -472.494 | 0.9101 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2023 | 114 | -697.118 | 0.7252 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2020 | 117 | -349.92 | 0.8834 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2021 | 126 | -1029.904 | 0.7176 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2022 | 187 | 363.908 | 1.0646 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2023 | 114 | -403.64 | 0.8515 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 285 | 197.398 | 1.0466 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 212 | -91.292 | 0.9619 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 183 | 416.024 | 1.1264 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 173 | -259.206 | 0.8777 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 285 | -86.6718 | 0.9716 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 212 | -192.1024 | 0.8953 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 183 | 75.5592 | 1.035 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 173 | 236.7075 | 1.1723 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 285 | 51.975 | 1.0233 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 212 | -531.412 | 0.6728 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 183 | -876.076 | 0.5047 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 173 | -135.756 | 0.8888 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 285 | -1317.0211 | 0.394 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 212 | -643.4599 | 0.4822 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 183 | -297.5977 | 0.7875 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 173 | -655.571 | 0.3553 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 285 | -1314.0705 | 0.4987 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 212 | -734.4033 | 0.533 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 183 | -301.5299 | 0.8362 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 173 | -332.4985 | 0.705 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 285 | 4035.38 | 1.8006 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 212 | -1029.566 | 0.7516 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 183 | 1084.098 | 1.2675 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 173 | 869.28 | 1.2806 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 285 | -919.218 | 0.7188 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 212 | -797.516 | 0.6148 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 183 | 145.1 | 1.0703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 173 | -236.082 | 0.8378 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 285 | 182.99 | 1.0481 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 212 | -1107.84 | 0.6112 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 183 | -310.034 | 0.9107 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 173 | -161.402 | 0.9196 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 285 | 1115.825 | 1.2467 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 212 | -1379.482 | 0.6053 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 183 | -49.462 | 0.9869 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 173 | 285.066 | 1.1304 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 1487 | -3174.742 | 0.7821 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 1441 | -5923.426 | 0.5254 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 1225 | -5696.52 | 0.6738 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1034 | -1620.582 | 0.8346 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 1487 | -3099.3137 | 0.7261 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 1441 | -5888.8732 | 0.426 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 1225 | -4913.1994 | 0.6034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1034 | -2215.924 | 0.7244 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 1487 | -4811.146 | 0.5466 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 1441 | -5803.088 | 0.375 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 1225 | -6212.118 | 0.4719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1034 | -2828.716 | 0.5994 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 1487 | -5892.8175 | 0.3618 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 1441 | -6438.5668 | 0.2396 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 1225 | -5906.1591 | 0.4115 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1034 | -3936.7547 | 0.3709 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 1487 | -4625.5904 | 0.5646 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 1441 | -6022.9073 | 0.3817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 1225 | -5150.4597 | 0.565 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1034 | -3556.2899 | 0.5272 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 1487 | 1936.616 | 1.0735 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 1441 | -2613.126 | 0.8646 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 1225 | 4304.784 | 1.1498 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1034 | -1411.124 | 0.9252 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 1487 | -4289.666 | 0.688 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 1441 | -5701.265 | 0.5143 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 1225 | -4706.561 | 0.7072 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1034 | -3139.872 | 0.6686 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 1487 | -3111.786 | 0.8278 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 1441 | -5370.78 | 0.6393 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 1225 | -2119.589 | 0.8973 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1034 | -2875.636 | 0.7758 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 1487 | -2819.764 | 0.8682 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 1441 | -5758.556 | 0.6637 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 1225 | -380.415 | 0.9829 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1034 | -1892.042 | 0.8642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 772 | -1081.663 | 0.8574 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 751 | -3010.036 | 0.5559 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 694 | -3679.613 | 0.6363 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 591 | -1238.502 | 0.7887 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 772 | -971.5991 | 0.8468 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 751 | -2874.3227 | 0.5074 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 694 | -3613.2434 | 0.5447 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 591 | -1214.4098 | 0.7588 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 772 | -2357.493 | 0.5497 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 751 | -2897.082 | 0.4023 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 694 | -4205.086 | 0.3771 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 591 | -2069.774 | 0.5 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 772 | -2936.3816 | 0.4383 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 751 | -3337.4229 | 0.2989 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 694 | -3313.9912 | 0.4867 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 591 | -2026.5509 | 0.471 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 772 | -2003.4183 | 0.6718 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 751 | -3073.2275 | 0.4554 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 694 | -3029.986 | 0.6151 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 591 | -1865.6405 | 0.6132 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 772 | 1615.554 | 1.1191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 751 | -1368.708 | 0.8628 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 694 | 1785.395 | 1.1129 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 591 | -1380.282 | 0.8739 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 772 | -2041.804 | 0.7008 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 751 | -2976.113 | 0.5256 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 694 | -3355.648 | 0.6318 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 591 | -1577.562 | 0.6882 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 772 | -1105.912 | 0.8789 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 751 | -3076.62 | 0.6202 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 694 | -1432.283 | 0.8709 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 591 | -1429.808 | 0.7934 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 772 | -609.83 | 0.9415 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 751 | -3224.314 | 0.6524 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 694 | 30.132 | 1.0026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 591 | -798.748 | 0.8937 |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2024 | 77 | -595.396 | 0.4291 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2025 | 87 | -132.366 | 0.8983 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2024 | 77 | -200.6831 | 0.6797 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2025 | 87 | 94.7493 | 1.0943 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2024 | 77 | -97.718 | 0.8027 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2025 | 87 | -184.887 | 0.7275 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2024 | 77 | -359.6696 | 0.1955 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2025 | 87 | -375.1424 | 0.4241 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2024 | 77 | -298.0028 | 0.4037 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2025 | 87 | -225.4983 | 0.7134 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2024 | 77 | -93.686 | 0.9088 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2025 | 87 | 3.557 | 1.0025 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2024 | 77 | -405.12 | 0.3289 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2025 | 87 | -361.484 | 0.5954 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2024 | 77 | -496.305 | 0.385 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2025 | 87 | -687.506 | 0.4763 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2024 | 77 | -384.146 | 0.5658 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2025 | 87 | -531.662 | 0.586 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2024 | 147 | -1849.955 | 0.4234 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2025 | 145 | -187.742 | 0.9509 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2024 | 147 | -1693.5824 | 0.3059 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2025 | 145 | -725.3158 | 0.7589 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2024 | 147 | -1165.958 | 0.2355 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2025 | 145 | -113.518 | 0.9404 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2024 | 147 | -1149.2062 | 0.3795 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2025 | 145 | -72.4997 | 0.9637 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2024 | 147 | -1165.3278 | 0.4668 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2025 | 145 | 217.6441 | 1.0822 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2024 | 147 | -1988.521 | 0.6569 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2025 | 145 | 2061.381 | 1.3443 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2024 | 147 | -612.093 | 0.7569 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2025 | 145 | 1499.853 | 1.5497 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2024 | 147 | -1149.8 | 0.7102 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2025 | 145 | 1304.193 | 1.3591 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2024 | 147 | -1706.605 | 0.6284 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2025 | 145 | 1076.105 | 1.228 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 210 | -796.065 | 0.7467 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 208 | 1463.198 | 1.3339 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 210 | -686.5802 | 0.691 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 208 | 1461.2355 | 1.5539 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 210 | -680.865 | 0.6235 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 208 | 1882.331 | 1.9224 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 210 | -925.2895 | 0.4178 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 208 | -1171.0805 | 0.4302 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 210 | -1033.4981 | 0.4717 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 208 | -761.7891 | 0.6677 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 210 | -92.763 | 0.9763 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 208 | 540.073 | 1.0708 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 210 | -433.954 | 0.7681 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 208 | 501.321 | 1.1886 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 210 | -296.072 | 0.8875 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 208 | 1435.239 | 1.3913 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 210 | -151.527 | 0.952 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 208 | 1708.578 | 1.3599 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 1253 | -3041.455 | 0.7845 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 1309 | 1653.861 | 1.0892 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 1253 | -3766.9299 | 0.6516 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 1309 | -810.792 | 0.9417 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 1253 | -3711.637 | 0.6133 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 1309 | -887.66 | 0.9251 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 1253 | -6244.6531 | 0.3031 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 1309 | -4951.0134 | 0.5033 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 1253 | -5304.0942 | 0.4831 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 1309 | -2641.607 | 0.7734 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 1253 | -1612.079 | 0.9348 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 1309 | 2062.606 | 1.062 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 1253 | -2900.084 | 0.7617 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 1309 | -3512.854 | 0.7885 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 1253 | -3295.28 | 0.8022 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 1309 | -2309.472 | 0.9 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 1253 | -3819.441 | 0.805 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 1309 | -3987.754 | 0.8581 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 661 | -1164.988 | 0.8466 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 694 | 1971.539 | 1.1881 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 661 | -1565.6655 | 0.7478 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 694 | -917.3826 | 0.8956 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 661 | -1346.03 | 0.7237 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 694 | -1330.62 | 0.802 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 661 | -3352.2941 | 0.3541 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 694 | -1988.0668 | 0.6552 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 661 | -2756.7589 | 0.5438 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 694 | -312.7854 | 0.955 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 661 | -244.743 | 0.9808 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 694 | 2118.961 | 1.1238 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 661 | -1548.293 | 0.7563 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 694 | -1449.347 | 0.8391 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 661 | -1971.223 | 0.7756 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 694 | -569.668 | 0.9548 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 661 | -1717.083 | 0.8264 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 694 | -1703.025 | 0.8882 |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|
| selection | -1 | 2020 | 36 | 213 | 1.8026/1.2421/4.1449 | 1.7063/1.4678/3.3511 |
| selection | -1 | 2020 | 108 | 213 | 3.4727/1.835/8.6326 | 2.6444/2.0605/5.5981 |
| selection | -1 | 2021 | 36 | 230 | 2.1144/1.5857/4.3453 | 1.8305/1.3699/4.3092 |
| selection | -1 | 2021 | 108 | 230 | 3.4251/2.4169/6.3546 | 3.1214/2.3811/6.9638 |
| selection | -1 | 2022 | 36 | 288 | 2.0266/1.5631/4.3146 | 1.853/1.4056/4.2982 |
| selection | -1 | 2022 | 108 | 288 | 3.8945/2.8502/9.1032 | 3.057/2.0665/6.7475 |
| selection | -1 | 2023 | 36 | 222 | 1.9025/1.32/4.6594 | 1.9188/1.3654/4.4598 |
| selection | -1 | 2023 | 108 | 222 | 3.2739/1.9824/7.8567 | 3.2133/1.9679/7.4733 |
| selection | 1 | 2020 | 36 | 2544 | 1.3246/1.076/2.7013 | 1.3857/0.9446/3.1228 |
| selection | 1 | 2020 | 108 | 2544 | 2.3077/1.7531/4.9331 | 2.2719/1.5126/5.26 |
| selection | 1 | 2021 | 36 | 2404 | 1.2513/0.9584/2.6323 | 1.3214/0.9421/2.8287 |
| selection | 1 | 2021 | 108 | 2404 | 2.0129/1.5636/4.5167 | 2.0651/1.4072/4.775 |
| selection | 1 | 2022 | 36 | 2102 | 1.3347/1.1028/2.771 | 1.3147/0.8807/2.6952 |
| selection | 1 | 2022 | 108 | 2102 | 2.2724/1.8087/4.8176 | 1.9583/1.2403/4.0845 |
| selection | 1 | 2023 | 36 | 1798 | 1.286/1.0118/2.6766 | 1.2797/0.7995/2.9928 |
| selection | 1 | 2023 | 108 | 1798 | 1.9872/1.4484/4.1655 | 1.9243/1.1453/4.9114 |
| holdout | -1 | 2024 | 36 | 224 | 1.9639/1.329/4.4934 | 1.917/1.4443/3.7851 |
| holdout | -1 | 2024 | 108 | 224 | 3.4699/2.0309/8.4298 | 3.2789/2.4634/6.8499 |
| holdout | -1 | 2025 | 36 | 232 | 1.9801/1.3509/4.0758 | 1.6905/1.3346/3.2074 |
| holdout | -1 | 2025 | 108 | 232 | 3.4144/2.2803/8.0241 | 2.6262/2.0601/5.4018 |
| holdout | 1 | 2024 | 36 | 2124 | 1.2281/0.9734/2.5663 | 1.3061/0.9551/2.9634 |
| holdout | 1 | 2024 | 108 | 2124 | 1.938/1.4724/4.1004 | 1.9888/1.3796/4.4079 |
| holdout | 1 | 2025 | 36 | 2211 | 1.2298/0.9153/2.424 | 1.3545/0.9355/2.8731 |
| holdout | 1 | 2025 | 108 | 2211 | 1.9388/1.4075/4.0682 | 2.2137/1.4831/4.6611 |

### Cost 6 (eligible keys: 5)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2020 | 96 | -1265.234 | 0.1599 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2021 | 104 | -449.72 | 0.6004 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2022 | 101 | -286.306 | 0.806 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2023 | 108 | -397.462 | 0.6642 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2020 | 96 | -972.5677 | 0.1758 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2021 | 104 | -381.1775 | 0.5974 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2022 | 101 | -475.5726 | 0.6002 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2023 | 108 | -530.0653 | 0.4585 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2020 | 96 | -796.491 | 0.1523 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2021 | 104 | -260.886 | 0.6789 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2022 | 101 | -605.538 | 0.2921 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2023 | 108 | -407.492 | 0.4738 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2020 | 96 | -801.6007 | 0.1145 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2021 | 104 | -613.054 | 0.0924 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2022 | 101 | -613.53 | 0.1877 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2023 | 108 | -787.0442 | 0.0188 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2020 | 96 | -803.9375 | 0.1969 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2021 | 104 | -536.5282 | 0.2639 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2022 | 101 | -650.0931 | 0.3183 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2023 | 108 | -832.6538 | 0.0555 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2020 | 96 | -592.234 | 0.6762 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2021 | 104 | -447.97 | 0.6128 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2022 | 101 | 264.682 | 1.142 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2023 | 108 | -463.718 | 0.623 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2020 | 96 | -651.004 | 0.3799 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2021 | 104 | -498.15 | 0.2784 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2022 | 101 | -625.358 | 0.372 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2023 | 108 | -798.094 | 0.1095 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2020 | 96 | -681.904 | 0.4922 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2021 | 104 | -317.828 | 0.5727 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2022 | 101 | -83.568 | 0.9163 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2023 | 108 | -739.36 | 0.2789 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2020 | 96 | -1014.534 | 0.395 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2021 | 104 | -354.812 | 0.5674 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2022 | 101 | 43.444 | 1.04 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2023 | 108 | -589.646 | 0.3842 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2020 | 117 | 784.085 | 1.2934 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2021 | 126 | -171.364 | 0.9415 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2022 | 187 | -1808.454 | 0.6278 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2023 | 114 | 298.824 | 1.1355 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2020 | 117 | 1189.4958 | 1.6349 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2021 | 126 | -164.6157 | 0.9198 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2022 | 187 | -1187.6722 | 0.6767 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2023 | 114 | 376.0841 | 1.2185 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2020 | 117 | 412.168 | 1.2596 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2021 | 126 | -365.264 | 0.7842 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2022 | 187 | -1423.59 | 0.5069 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2023 | 114 | -117.124 | 0.9123 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2020 | 117 | -966.6407 | 0.3225 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2021 | 126 | -1103.8089 | 0.3485 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2022 | 187 | -921.1537 | 0.6478 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2023 | 114 | -784.6668 | 0.4054 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2020 | 117 | -834.9964 | 0.5042 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2021 | 126 | -726.9703 | 0.6154 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2022 | 187 | -1234.1733 | 0.648 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2023 | 114 | -577.3066 | 0.6274 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2020 | 117 | -416.952 | 0.9002 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2021 | 126 | -1019.318 | 0.7679 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2022 | 187 | 230.108 | 1.0281 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2023 | 114 | -1098.946 | 0.7262 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2020 | 117 | -1444.603 | 0.434 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2021 | 126 | -962.094 | 0.608 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2022 | 187 | -1365.012 | 0.6646 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2023 | 114 | -750.216 | 0.614 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2020 | 117 | -989.008 | 0.6709 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2021 | 126 | -980.672 | 0.6824 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2022 | 187 | -846.494 | 0.8443 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2023 | 114 | -925.118 | 0.6521 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2020 | 117 | -583.92 | 0.8132 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2021 | 126 | -1281.904 | 0.6612 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2022 | 187 | -10.092 | 0.9983 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2023 | 114 | -631.64 | 0.7784 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 285 | -372.602 | 0.9202 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 212 | -515.292 | 0.8097 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 183 | 50.024 | 1.0141 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 173 | -605.206 | 0.7453 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 285 | -656.6718 | 0.8137 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 212 | -616.1024 | 0.7178 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 183 | -290.4408 | 0.8819 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 173 | -109.2925 | 0.9337 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 285 | -518.025 | 0.8109 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 212 | -955.412 | 0.5218 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 183 | -1242.076 | 0.4115 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 173 | -481.756 | 0.6828 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 285 | -1887.0211 | 0.2703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 212 | -1067.4599 | 0.3055 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 183 | -663.5977 | 0.5897 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 173 | -1001.571 | 0.2049 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 285 | -1884.0705 | 0.3798 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 212 | -1158.4033 | 0.3809 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 183 | -667.5299 | 0.6811 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 173 | -678.4985 | 0.4995 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 285 | 3465.38 | 1.6527 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 212 | -1453.566 | 0.6661 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 183 | 718.098 | 1.1703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 173 | 523.28 | 1.1608 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 285 | -1489.218 | 0.5878 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 212 | -1221.516 | 0.4734 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 183 | -220.9 | 0.9015 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 173 | -582.082 | 0.6455 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 285 | -387.01 | 0.9055 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 212 | -1531.84 | 0.5011 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 183 | -676.034 | 0.814 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 173 | -507.402 | 0.7675 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 285 | 545.825 | 1.1132 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 212 | -1803.482 | 0.5156 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 183 | -415.462 | 0.894 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 173 | -60.934 | 0.974 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 1487 | -6148.742 | 0.6334 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 1441 | -8805.426 | 0.4019 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 1225 | -8146.52 | 0.5755 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1034 | -3688.582 | 0.6739 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 1487 | -6073.3137 | 0.5581 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 1441 | -8770.8732 | 0.3093 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 1225 | -7363.1994 | 0.4883 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1034 | -4283.924 | 0.56 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 1487 | -7785.146 | 0.4101 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 1441 | -8685.088 | 0.2652 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 1225 | -8662.118 | 0.3763 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1034 | -4896.716 | 0.4474 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 1487 | -8866.8175 | 0.227 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 1441 | -9320.5668 | 0.1344 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 1225 | -8356.1591 | 0.2889 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1034 | -6004.7547 | 0.2226 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 1487 | -7599.5904 | 0.4069 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 1441 | -8904.9073 | 0.2561 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 1225 | -7600.4597 | 0.4434 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1034 | -5624.2899 | 0.3759 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 1487 | -1037.384 | 0.9628 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 1441 | -5495.126 | 0.7369 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 1225 | 1854.784 | 1.0621 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1034 | -3479.124 | 0.8257 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 1487 | -7263.666 | 0.5316 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 1441 | -8583.265 | 0.3703 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 1225 | -7156.561 | 0.5897 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1034 | -5207.872 | 0.5132 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 1487 | -6085.786 | 0.691 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 1441 | -8252.78 | 0.5034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 1225 | -4569.589 | 0.7913 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1034 | -4943.636 | 0.647 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 1487 | -5793.764 | 0.748 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 1441 | -8640.556 | 0.5407 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 1225 | -2830.415 | 0.8792 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1034 | -3960.042 | 0.7374 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 772 | -2625.663 | 0.6985 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 751 | -4512.036 | 0.4314 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 694 | -5067.613 | 0.5428 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 591 | -2420.502 | 0.6403 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 772 | -2515.5991 | 0.6664 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 751 | -4376.3227 | 0.3804 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 694 | -5001.2434 | 0.4462 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 591 | -2396.4098 | 0.5989 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 772 | -3901.493 | 0.4072 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 751 | -4399.082 | 0.2868 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 694 | -5593.086 | 0.2985 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 591 | -3251.774 | 0.3721 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 772 | -4480.3816 | 0.2872 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 751 | -4839.4229 | 0.1744 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 694 | -4701.9912 | 0.359 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 591 | -3208.5509 | 0.2979 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 772 | -3547.4183 | 0.504 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 751 | -4575.2275 | 0.3202 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 694 | -4417.986 | 0.5008 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 591 | -3047.6405 | 0.4583 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 772 | 71.554 | 1.005 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 751 | -2870.708 | 0.7347 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 694 | 397.395 | 1.0242 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 591 | -2562.282 | 0.7786 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 772 | -3585.804 | 0.5368 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 751 | -4478.113 | 0.3842 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 694 | -4743.648 | 0.5208 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 591 | -2759.562 | 0.5216 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 772 | -2649.912 | 0.7345 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 751 | -4578.62 | 0.4921 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 694 | -2820.283 | 0.7615 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 591 | -2611.808 | 0.6567 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 772 | -2153.83 | 0.8089 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 751 | -4726.314 | 0.5357 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 694 | -1357.868 | 0.8895 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 591 | -1980.748 | 0.7576 |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2024 | 77 | -749.396 | 0.3667 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2025 | 87 | -306.366 | 0.789 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2024 | 77 | -354.6831 | 0.5399 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2025 | 87 | -79.2507 | 0.9319 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2024 | 77 | -251.718 | 0.6098 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2025 | 87 | -358.887 | 0.575 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2024 | 77 | -513.6696 | 0.1058 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2025 | 87 | -549.1424 | 0.2857 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2024 | 77 | -452.0028 | 0.2722 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2025 | 87 | -399.4983 | 0.5624 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2024 | 77 | -247.686 | 0.7773 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2025 | 87 | -170.443 | 0.8856 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2024 | 77 | -559.12 | 0.2244 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2025 | 87 | -535.484 | 0.4731 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2024 | 77 | -650.305 | 0.29 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2025 | 87 | -861.506 | 0.3974 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2024 | 77 | -538.146 | 0.4532 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2025 | 87 | -705.662 | 0.4961 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2024 | 147 | -2143.955 | 0.3808 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2025 | 145 | -477.742 | 0.8819 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2024 | 147 | -1987.5824 | 0.266 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2025 | 145 | -1015.3158 | 0.6882 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2024 | 147 | -1459.958 | 0.1912 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2025 | 145 | -403.518 | 0.8133 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2024 | 147 | -1443.2062 | 0.2977 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2025 | 145 | -362.4997 | 0.8316 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2024 | 147 | -1459.3278 | 0.3939 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2025 | 145 | -72.3559 | 0.9745 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2024 | 147 | -2282.521 | 0.618 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2025 | 145 | 1771.381 | 1.288 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2024 | 147 | -906.093 | 0.6638 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2025 | 145 | 1209.853 | 1.4215 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2024 | 147 | -1443.8 | 0.6512 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2025 | 145 | 1014.193 | 1.2675 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2024 | 147 | -2000.605 | 0.5817 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2025 | 145 | 786.105 | 1.1613 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 210 | -1216.065 | 0.6489 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 208 | 1047.198 | 1.2223 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 210 | -1106.5802 | 0.5701 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 208 | 1045.2355 | 1.3486 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 210 | -1100.865 | 0.496 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 208 | 1466.331 | 1.6083 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 210 | -1345.2895 | 0.2837 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 208 | -1587.0805 | 0.3267 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 210 | -1453.4981 | 0.3603 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 208 | -1177.7891 | 0.5485 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 210 | -512.763 | 0.8758 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 208 | 124.073 | 1.0158 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 210 | -853.954 | 0.5942 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 208 | 85.321 | 1.0294 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 210 | -716.072 | 0.749 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 208 | 1019.239 | 1.2622 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 210 | -571.527 | 0.8305 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 208 | 1292.578 | 1.2603 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 1253 | -5547.455 | 0.6534 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 1309 | -964.139 | 0.9529 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 1253 | -6272.9299 | 0.5132 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 1309 | -3428.792 | 0.7865 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 1253 | -6217.637 | 0.4726 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 1309 | -3505.66 | 0.7513 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 1253 | -8750.6531 | 0.1882 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 1309 | -7569.0134 | 0.3601 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 1253 | -7810.0942 | 0.3551 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 1309 | -5259.607 | 0.6124 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 1253 | -4118.079 | 0.8419 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 1309 | -555.394 | 0.984 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 1253 | -5406.084 | 0.6029 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 1309 | -6130.854 | 0.6627 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 1253 | -5801.28 | 0.6788 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 1309 | -4927.472 | 0.7994 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 1253 | -6325.441 | 0.6987 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 1309 | -6605.754 | 0.7768 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 661 | -2486.988 | 0.7101 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 694 | 583.539 | 1.0508 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 661 | -2887.6655 | 0.6025 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 694 | -2305.3826 | 0.7669 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 661 | -2668.03 | 0.5568 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 694 | -2718.62 | 0.6567 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 661 | -4674.2941 | 0.2308 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 694 | -3376.0668 | 0.4927 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 661 | -4078.7589 | 0.4151 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 694 | -1700.7854 | 0.7847 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 661 | -1566.743 | 0.8834 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 694 | 730.961 | 1.0409 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 661 | -2870.293 | 0.5971 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 694 | -2837.347 | 0.7117 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 661 | -3293.223 | 0.6553 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 694 | -1957.668 | 0.8538 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 661 | -3039.083 | 0.7145 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 694 | -3091.025 | 0.8073 |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|
| selection | -1 | 2020 | 36 | 213 | 1.8026/1.2421/4.1449 | 1.7063/1.4678/3.3511 |
| selection | -1 | 2020 | 108 | 213 | 3.4727/1.835/8.6326 | 2.6444/2.0605/5.5981 |
| selection | -1 | 2021 | 36 | 230 | 2.1144/1.5857/4.3453 | 1.8305/1.3699/4.3092 |
| selection | -1 | 2021 | 108 | 230 | 3.4251/2.4169/6.3546 | 3.1214/2.3811/6.9638 |
| selection | -1 | 2022 | 36 | 288 | 2.0266/1.5631/4.3146 | 1.853/1.4056/4.2982 |
| selection | -1 | 2022 | 108 | 288 | 3.8945/2.8502/9.1032 | 3.057/2.0665/6.7475 |
| selection | -1 | 2023 | 36 | 222 | 1.9025/1.32/4.6594 | 1.9188/1.3654/4.4598 |
| selection | -1 | 2023 | 108 | 222 | 3.2739/1.9824/7.8567 | 3.2133/1.9679/7.4733 |
| selection | 1 | 2020 | 36 | 2544 | 1.3246/1.076/2.7013 | 1.3857/0.9446/3.1228 |
| selection | 1 | 2020 | 108 | 2544 | 2.3077/1.7531/4.9331 | 2.2719/1.5126/5.26 |
| selection | 1 | 2021 | 36 | 2404 | 1.2513/0.9584/2.6323 | 1.3214/0.9421/2.8287 |
| selection | 1 | 2021 | 108 | 2404 | 2.0129/1.5636/4.5167 | 2.0651/1.4072/4.775 |
| selection | 1 | 2022 | 36 | 2102 | 1.3347/1.1028/2.771 | 1.3147/0.8807/2.6952 |
| selection | 1 | 2022 | 108 | 2102 | 2.2724/1.8087/4.8176 | 1.9583/1.2403/4.0845 |
| selection | 1 | 2023 | 36 | 1798 | 1.286/1.0118/2.6766 | 1.2797/0.7995/2.9928 |
| selection | 1 | 2023 | 108 | 1798 | 1.9872/1.4484/4.1655 | 1.9243/1.1453/4.9114 |
| holdout | -1 | 2024 | 36 | 224 | 1.9639/1.329/4.4934 | 1.917/1.4443/3.7851 |
| holdout | -1 | 2024 | 108 | 224 | 3.4699/2.0309/8.4298 | 3.2789/2.4634/6.8499 |
| holdout | -1 | 2025 | 36 | 232 | 1.9801/1.3509/4.0758 | 1.6905/1.3346/3.2074 |
| holdout | -1 | 2025 | 108 | 232 | 3.4144/2.2803/8.0241 | 2.6262/2.0601/5.4018 |
| holdout | 1 | 2024 | 36 | 2124 | 1.2281/0.9734/2.5663 | 1.3061/0.9551/2.9634 |
| holdout | 1 | 2024 | 108 | 2124 | 1.938/1.4724/4.1004 | 1.9888/1.3796/4.4079 |
| holdout | 1 | 2025 | 36 | 2211 | 1.2298/0.9153/2.424 | 1.3545/0.9355/2.8731 |
| holdout | 1 | 2025 | 108 | 2211 | 1.9388/1.4075/4.0682 | 2.2137/1.4831/4.6611 |

## XAUUSD 3m (history candles: 693459)
### Cost 1.6 (eligible keys: 0)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|

### Cost 2.4 (eligible keys: 0)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|

## XAUUSD 5m (history candles: 416009)
### Cost 1.6 (eligible keys: 0)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|

### Cost 2.4 (eligible keys: 0)
#### selection
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### holdout
| concept | dir | session | exit | year | trades | net | PF |
|---|---:|---|---|---:|---:|---:|---:|
| _none_ |  |  |  |  | 0 |  |  |

#### MFE/MAE excursions (ATR units)
| split | dir | year | horizon min | trades | MFE mean/median/p90 | MAE mean/median/p90 |
|---|---:|---:|---:|---:|---|---|

## Selection result and interpretation

The winner is selected separately for each eligible concept/direction/session. The same selected exit is then evaluated on holdout; holdout is never re-selected.

| instrument/tf | cost | concept | dir | session | selection winner | selection net/PF | same exit holdout net/PF |
|---|---:|---|---:|---|---|---|---|
| NSXUSD/3m | 4 | reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 4262.089/1.0848 | -949.587/0.9907 |
| NSXUSD/3m | 4 | reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 3239.58/1.1469 | 1437.705/1.0281 |
| NSXUSD/3m | 4 | reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 1295.506/2.1179 | 1547.091/2.4177 |
| NSXUSD/3m | 4 | reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 1349.976/2.2224 | 1545.348/2.5006 |
| NSXUSD/3m | 6 | reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 122.089/1.0023 | -10013.587/0.9062 |
| NSXUSD/3m | 6 | reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 561.58/1.024 | -3116.295/0.9418 |
| NSXUSD/3m | 6 | reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 1203.506/2.0005 | 1337.091/2.1264 |
| NSXUSD/3m | 6 | reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 1263.976/2.1064 | 1357.348/2.2186 |
| NSXUSD/5m | 4 | reject_down_avwap_eq_prev | -1 | Asia | time_108 | 466.682/1.2679 | -90.129/0.9628 |
| NSXUSD/5m | 4 | reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 1423.4958/1.8466 | -2418.8982/0.556 |
| NSXUSD/5m | 4 | reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 4035.38/1.8006 | 447.31/1.0387 |
| NSXUSD/5m | 4 | reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 4304.784/1.1498 | 450.527/1.0078 |
| NSXUSD/5m | 4 | reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 1785.395/1.1129 | 1874.218/1.0628 |
| NSXUSD/5m | 6 | reject_down_avwap_eq_prev | -1 | Asia | time_108 | 264.682/1.142 | -418.129/0.8393 |
| NSXUSD/5m | 6 | reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 1189.4958/1.6349 | -3002.8982/0.4965 |
| NSXUSD/5m | 6 | reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 3465.38/1.6527 | -388.69/0.9676 |
| NSXUSD/5m | 6 | reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 1854.784/1.0621 | -4673.473/0.923 |
| NSXUSD/5m | 6 | reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 397.395/1.0242 | -835.782/0.9733 |

At NSXUSD cost 4, most selection winners are time_108, with S1 winning only the 5m New York-open short row; several selected exits turn negative on holdout. At cost 6, time_108 remains the selection winner for most rows but is negative on holdout for several rows. XAUUSD has no surviving/tentative T-323 keys at either cost, so no XAUUSD exit is supported. These results are exploratory and must not be called robust or enabled for trading.

Safety tests passed: gap-through-stop, same-bar stop-before-flip, S2 next-bar arming, end-of-day cap bar/price, and time exit bar. Focused tests: python -m pytest -q tests/unit/test_t323_study.py -k exit_study (4 passed); Ruff, format and compileall passed.
