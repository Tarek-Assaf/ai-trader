# T-325 exit study (review-cycle 2 rerun)

Source commit: `a143865`.
Study command: `python /research/scripts/research/t325_exit_study.py --t323-dir /workspace/state/discovery/t323 --out-dir /out --source-commit a143865 (NSXUSD 3m/5m full rerun; XAUUSD 5m empty-eligibility rerun; XAUUSD 3m same no-eligible result)`.
Report command: `python scripts/research/render_t325_exit_report.py --out-dir C:\Users\TAREKA~1\AppData\Local\Temp\t325r3 --output docs\evidence\t325_exit_study.md`.

This report is generated entirely from the completed JSON outputs; no rows are recomputed while rendering.
The study is read-only research on preserved T-323 rows. No config, gate, risk, spend, pause/kill, broker, demo/live or deployment setting changed.

Rules: S1 and S2 are flip-or-stop (stop is checked first on the same bar; S1 is armed at entry and S2 from the next bar); flip is reported separately. Time exits have no stop-loss and close at entry_index + ceil(minutes/timeframe) - 1. Excursions use the same inclusive window.
Eligibility is selected once from the lower-cost run and held fixed for the higher-cost run. Rows are never combined across concepts, directions or sessions. The winner is selected on the 2020–2023 total and the same exit is shown on the 2024–2025 holdout.

## NSXUSD 3m

### Cost 4.0 (eligible keys: 4)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 2556 | -7959.2990 | 0.5428 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 2472 | -9548.6347 | 0.3873 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 2070 | -6506.1191 | 0.6313 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1877 | -6320.8976 | 0.5092 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 2556 | -7864.3770 | 0.5026 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 2472 | -10260.6580 | 0.2985 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 2070 | -7576.9680 | 0.5410 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1877 | -7122.3320 | 0.3973 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 2556 | -7945.5900 | 0.6362 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 2472 | -10057.2120 | 0.4644 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 2070 | -8579.5780 | 0.6517 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1877 | -5790.7060 | 0.6230 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 2556 | -10675.0102 | 0.2555 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 2472 | -11381.2507 | 0.1544 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 2070 | -9075.0828 | 0.3553 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1877 | -8247.4640 | 0.2080 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 2556 | -9324.8303 | 0.4325 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 2472 | -10481.2854 | 0.3019 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 2070 | -7823.1885 | 0.5338 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1877 | -7569.5452 | 0.3736 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 2556 | 3194.1810 | 1.0742 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 2472 | -2553.0180 | 0.9204 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 2070 | 4262.0890 | 1.0848 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1877 | -4424.5680 | 0.8678 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 2556 | -7879.2860 | 0.6593 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 2472 | -10033.3150 | 0.4948 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 2070 | -6373.7660 | 0.7495 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1877 | -6242.9560 | 0.6259 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 2556 | -5336.7890 | 0.8202 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 2472 | -8325.3500 | 0.6579 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 2070 | -5476.5870 | 0.8423 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1877 | -5834.8520 | 0.7381 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 2556 | -4047.8550 | 0.8840 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 2472 | -8233.3360 | 0.7038 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 2070 | -3266.0680 | 0.9188 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1877 | -4457.6500 | 0.8210 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 1339 | -3938.8952 | 0.6022 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 1207 | -4856.7362 | 0.4082 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 1050 | -3013.9783 | 0.6970 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 999 | -3531.8820 | 0.5216 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 1339 | -4218.0070 | 0.4906 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 1207 | -5030.3540 | 0.2933 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 1050 | -4201.4560 | 0.5124 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 999 | -3550.5400 | 0.4278 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 1339 | -4364.7140 | 0.6346 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 1207 | -5259.9780 | 0.4448 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 1050 | -4343.5220 | 0.6706 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 999 | -3145.2360 | 0.6236 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 1339 | -4937.6665 | 0.3666 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 1207 | -5499.5224 | 0.2071 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 1050 | -4058.2170 | 0.4684 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 999 | -4083.7955 | 0.2858 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 1339 | -4101.5269 | 0.5642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 1207 | -5056.3659 | 0.3740 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 1050 | -3430.4130 | 0.6454 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 999 | -3808.3569 | 0.4588 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 1339 | 3239.5800 | 1.1469 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 1207 | -1240.4060 | 0.9197 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 1050 | 2312.3300 | 1.0944 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 999 | -3121.5980 | 0.8259 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 1339 | -3755.8780 | 0.6814 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 1207 | -5036.4110 | 0.4839 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 1050 | -3139.4970 | 0.7549 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 999 | -3417.4100 | 0.6156 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 1339 | -2044.8500 | 0.8660 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 1207 | -4058.8320 | 0.6558 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 1050 | -3046.3230 | 0.8311 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 999 | -3131.8820 | 0.7324 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 1339 | -800.2910 | 0.9554 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 1207 | -4058.0240 | 0.6979 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 1050 | -1870.9080 | 0.9086 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 999 | -2214.6560 | 0.8276 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 46 | 606.5638 | 2.8951 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 54 | 574.8011 | 2.3674 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 46 | 167.5250 | 1.2397 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 39 | -122.6045 | 0.6667 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 46 | -8.9390 | 0.9653 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 54 | 169.4180 | 1.5248 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 46 | 62.8000 | 1.1353 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 39 | -73.0540 | 0.7216 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 46 | 513.5090 | 2.1186 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 54 | 490.6660 | 1.8812 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 46 | 575.8240 | 1.7126 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 39 | -283.1960 | 0.4791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 46 | -3.1431 | 0.9834 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 54 | -178.1476 | 0.4229 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 46 | -353.7236 | 0.3760 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 39 | -245.8132 | 0.1923 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 46 | 50.0754 | 1.1799 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 54 | -43.7078 | 0.8731 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 46 | -374.3500 | 0.4438 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 39 | -161.9614 | 0.4821 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 46 | 469.5790 | 1.9101 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 54 | 392.4880 | 1.5124 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 46 | 1295.5060 | 2.1179 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 39 | 6.9680 | 1.0102 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 46 | 209.2190 | 1.8198 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 54 | 202.0080 | 1.5911 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 46 | -310.9500 | 0.6414 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 39 | 152.0640 | 1.4710 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 46 | 217.8290 | 1.6024 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 54 | 271.5860 | 1.8397 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 46 | 141.8820 | 1.1649 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 39 | 140.2880 | 1.2720 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 46 | 504.8690 | 2.2856 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 54 | 349.5080 | 1.7618 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 46 | 618.5840 | 1.6999 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 39 | 68.6140 | 1.1530 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2020 | 43 | 546.5505 | 2.7369 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2021 | 48 | 577.0221 | 2.4687 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2022 | 43 | 205.4874 | 1.3109 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2023 | 34 | -130.3779 | 0.6118 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2020 | 43 | -42.4190 | 0.8271 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2021 | 48 | 158.6760 | 1.5146 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2022 | 43 | 77.8300 | 1.1732 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2023 | 34 | -92.7420 | 0.6134 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2020 | 43 | 456.6890 | 2.0138 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2021 | 48 | 496.8920 | 1.9459 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2022 | 43 | 607.4540 | 1.7823 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2023 | 34 | -297.4660 | 0.4232 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 43 | -5.5448 | 0.9698 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 48 | -171.0576 | 0.4019 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 43 | -303.9129 | 0.4122 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 34 | -218.5329 | 0.2047 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 43 | 31.8654 | 1.1167 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 48 | -37.3085 | 0.8809 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 43 | -324.5393 | 0.4793 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 34 | -144.9561 | 0.4881 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 43 | 409.1790 | 1.8009 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 48 | 377.8220 | 1.5096 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 43 | 1349.9760 | 2.2224 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 34 | 5.3580 | 1.0084 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 43 | 150.7890 | 1.6016 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 48 | 198.2620 | 1.6201 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 43 | -300.6500 | 0.6441 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 34 | 140.3940 | 1.4800 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 43 | 153.4390 | 1.4311 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 48 | 259.6300 | 1.8754 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 43 | 200.0120 | 1.2493 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 34 | 135.8480 | 1.2911 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 43 | 444.4690 | 2.1465 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 48 | 334.8420 | 1.7712 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 43 | 673.0540 | 1.8115 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 34 | 67.0040 | 1.1664 |

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 2228 | -7275.0152 | 0.5587 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 2304 | -8038.5675 | 0.5817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 2228 | -7316.0990 | 0.5049 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 2304 | -5892.4210 | 0.6523 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 2228 | -6474.6500 | 0.6807 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 2304 | -6126.1880 | 0.7490 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 2228 | -10138.5344 | 0.2430 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 2304 | -10068.5853 | 0.3553 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 2228 | -8929.7596 | 0.4191 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 2304 | -8354.4721 | 0.5415 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 2228 | 1801.8980 | 1.0427 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 2304 | -2751.4850 | 0.9539 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 2228 | -7267.8150 | 0.6719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 2304 | -6985.2880 | 0.7531 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 2228 | -4780.4330 | 0.8321 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 2304 | -6506.4050 | 0.8297 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 2228 | -3821.7430 | 0.8875 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 2304 | -7077.8530 | 0.8506 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 1140 | -3747.0456 | 0.5970 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 1137 | -4246.7589 | 0.6064 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 1140 | -3453.8710 | 0.5375 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 1137 | -2334.2400 | 0.7262 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 1140 | -2962.6930 | 0.7191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 1137 | -3291.0380 | 0.7426 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 1140 | -5334.8892 | 0.2948 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 1137 | -5244.6480 | 0.4017 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 1140 | -4788.1179 | 0.4654 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 1137 | -3986.1228 | 0.6157 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 1140 | 2123.1080 | 1.1026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 1137 | -685.4030 | 0.9775 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 1140 | -3772.6650 | 0.6616 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 1137 | -2844.9140 | 0.7938 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 1140 | -2409.0240 | 0.8307 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 1137 | -3244.5860 | 0.8333 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 1140 | -1228.0120 | 0.9273 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 1137 | -2435.1230 | 0.8984 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 75 | 358.0589 | 1.5459 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 30 | -278.0217 | 0.2784 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 75 | 408.8720 | 1.9172 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 30 | -240.5790 | 0.0000 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 75 | 820.2050 | 2.0937 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 30 | -268.8070 | 0.4444 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 75 | -282.0324 | 0.4236 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 30 | -116.3121 | 0.4785 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 75 | -100.1049 | 0.8182 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 30 | -230.7230 | 0.2908 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 75 | 1312.9050 | 2.8503 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 30 | 234.1860 | 1.6135 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 75 | 331.8140 | 1.5952 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 30 | -176.6370 | 0.3944 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 75 | 699.6520 | 2.1343 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 30 | -133.0400 | 0.6111 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 75 | 818.0010 | 2.1100 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 30 | -66.7650 | 0.8559 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2024 | 66 | 326.8131 | 1.5236 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2025 | 28 | -255.9815 | 0.2953 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2024 | 66 | 372.4450 | 1.8883 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2025 | 28 | -230.6770 | 0.0000 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2024 | 66 | 786.6540 | 2.0917 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2025 | 28 | -242.7270 | 0.4698 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 66 | -261.8652 | 0.4295 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 28 | -116.6876 | 0.4603 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 66 | -87.7674 | 0.8283 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 28 | -208.6828 | 0.3120 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 66 | 1290.4790 | 2.9289 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 28 | 254.8690 | 1.7064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 66 | 312.6300 | 1.5810 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 28 | -141.5360 | 0.4484 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 66 | 658.0690 | 2.1157 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 28 | -116.6370 | 0.6419 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 66 | 795.1750 | 2.1411 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 28 | -46.0820 | 0.8958 |

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 8975 | 478.6840 | 1.0030 | 4532 | -949.5870 | 0.9907 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 4595 | 1189.9060 | 1.0149 | 2277 | 1437.7050 | 1.0281 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 185 | 2164.5410 | 1.6922 | 105 | 1547.0910 | 2.4177 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 168 | 2142.3350 | 1.7148 | 94 | 1545.3480 | 2.5006 |

#### Per-row MFE/MAE (selection window)

| concept | dir | session | year | minutes | trades | MFE mean | MFE median | MFE p90 | MAE mean | MAE median | MAE p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 36 | 2556 | 1.6794 | 1.3607 | 3.4090 | 1.7303 | 1.1873 | 3.7765 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 36 | 2472 | 1.5728 | 1.1644 | 3.3232 | 1.6581 | 1.1795 | 3.5799 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 36 | 2070 | 1.7087 | 1.3900 | 3.6204 | 1.6442 | 1.0950 | 3.4651 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 36 | 1877 | 1.6062 | 1.2230 | 3.4597 | 1.5735 | 0.9869 | 3.5627 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 108 | 2556 | 3.0068 | 2.3048 | 6.4012 | 2.9108 | 1.9620 | 6.6350 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 108 | 2472 | 2.6413 | 2.0453 | 5.8763 | 2.6376 | 1.8626 | 5.9125 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 108 | 2070 | 2.9863 | 2.3063 | 6.5135 | 2.6089 | 1.6329 | 5.5176 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 108 | 1877 | 2.5876 | 1.8519 | 5.5444 | 2.4562 | 1.4778 | 6.0220 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 36 | 1339 | 1.6776 | 1.3534 | 3.3701 | 1.7274 | 1.1868 | 3.7555 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 36 | 1207 | 1.5643 | 1.1644 | 3.3232 | 1.6394 | 1.2040 | 3.5378 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 36 | 1050 | 1.7147 | 1.4108 | 3.6375 | 1.6922 | 1.1005 | 3.4684 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 36 | 999 | 1.6282 | 1.2021 | 3.5335 | 1.5462 | 0.9772 | 3.5750 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 108 | 1339 | 3.0308 | 2.2823 | 6.5797 | 2.9184 | 1.9592 | 6.5730 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 108 | 1207 | 2.5887 | 2.0091 | 5.6999 | 2.6208 | 1.8626 | 5.8115 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 108 | 1050 | 2.9859 | 2.3100 | 6.3191 | 2.5961 | 1.6670 | 5.4035 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 108 | 999 | 2.5951 | 1.8943 | 5.4164 | 2.4480 | 1.4513 | 5.9711 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2020 | 36 | 46 | 1.8601 | 1.8277 | 3.3868 | 1.4712 | 0.9377 | 3.0802 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2021 | 36 | 54 | 1.8343 | 1.6717 | 3.4358 | 1.4364 | 0.9756 | 3.6038 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2022 | 36 | 46 | 1.6696 | 1.2023 | 3.7690 | 1.6178 | 1.2920 | 3.3027 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2023 | 36 | 39 | 2.2895 | 1.2848 | 4.1966 | 1.3700 | 0.8402 | 3.2799 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2020 | 108 | 46 | 2.8048 | 2.5050 | 6.4046 | 2.6608 | 1.0216 | 8.8960 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2021 | 108 | 54 | 2.9222 | 2.3586 | 6.0022 | 2.1937 | 1.2594 | 5.4189 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2022 | 108 | 46 | 3.0790 | 1.8025 | 7.6317 | 2.2780 | 1.6180 | 4.1247 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2023 | 108 | 39 | 2.8195 | 1.7331 | 5.2596 | 2.9437 | 0.9577 | 8.5414 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2020 | 36 | 43 | 1.7748 | 1.4664 | 3.3330 | 1.5505 | 0.9806 | 3.0802 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2021 | 36 | 48 | 1.8958 | 1.6810 | 4.7181 | 1.5523 | 1.1738 | 3.6444 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2022 | 36 | 43 | 1.7346 | 1.3817 | 3.7690 | 1.6726 | 1.2920 | 3.3027 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2023 | 36 | 34 | 2.3801 | 1.3912 | 4.1966 | 1.4466 | 0.8690 | 3.2799 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2020 | 108 | 43 | 2.7833 | 2.4679 | 6.3934 | 2.8232 | 1.1013 | 8.8960 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2021 | 108 | 48 | 3.1149 | 2.6064 | 6.5066 | 2.3887 | 1.8946 | 7.0415 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2022 | 108 | 43 | 3.2424 | 1.9356 | 7.6317 | 2.3762 | 1.6180 | 4.1247 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2023 | 108 | 34 | 2.9881 | 1.7938 | 5.2596 | 3.2457 | 1.3761 | 8.5414 |

### Cost 6.0 (eligible keys: 4)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 2556 | -13071.2990 | 0.3980 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 2472 | -14492.6347 | 0.2716 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 2070 | -10646.1191 | 0.4948 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1877 | -10074.8976 | 0.3734 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 2556 | -12976.3770 | 0.3608 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 2472 | -15204.6580 | 0.2034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 2070 | -11716.9680 | 0.4163 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1877 | -10876.3320 | 0.2838 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 2556 | -13057.5900 | 0.4930 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 2472 | -15001.2120 | 0.3416 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 2070 | -12719.5780 | 0.5412 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1877 | -9544.7060 | 0.4776 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 2556 | -15787.0102 | 0.1471 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 2472 | -16325.2507 | 0.0768 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 2070 | -13215.0828 | 0.2268 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1877 | -12001.4640 | 0.1049 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 2556 | -14436.8303 | 0.2924 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 2472 | -15425.2854 | 0.1898 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 2070 | -11963.1885 | 0.3975 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1877 | -11323.5452 | 0.2433 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 2556 | -1917.8190 | 0.9580 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 2472 | -7497.0180 | 0.7845 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 2070 | 122.0890 | 1.0023 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1877 | -8178.5680 | 0.7701 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 2556 | -12991.2860 | 0.5057 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 2472 | -14977.3150 | 0.3539 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 2070 | -10513.7660 | 0.6219 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1877 | -9996.9560 | 0.4760 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 2556 | -10448.7890 | 0.6797 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 2472 | -13269.3500 | 0.5151 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 2070 | -9616.5870 | 0.7397 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1877 | -9588.8520 | 0.6072 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 2556 | -9159.8550 | 0.7572 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 2472 | -13177.3360 | 0.5711 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 2070 | -7406.0680 | 0.8252 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1877 | -8211.6500 | 0.6961 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 1339 | -6616.8952 | 0.4525 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 1207 | -7270.7362 | 0.2909 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 1050 | -5113.9783 | 0.5596 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 999 | -5529.8820 | 0.3880 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 1339 | -6896.0070 | 0.3529 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 1207 | -7444.3540 | 0.1987 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 1050 | -6301.4560 | 0.3963 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 999 | -5548.5400 | 0.3055 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 1339 | -7042.7140 | 0.4960 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 1207 | -7673.9780 | 0.3282 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 1050 | -6443.5220 | 0.5623 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 999 | -5143.2360 | 0.4797 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 1339 | -7615.6665 | 0.2220 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 1207 | -7913.5224 | 0.1067 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 1050 | -6158.2170 | 0.3128 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 999 | -6081.7955 | 0.1526 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 1339 | -6779.5269 | 0.4026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 1207 | -7470.3659 | 0.2465 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 1050 | -5530.4130 | 0.5023 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 999 | -5806.3569 | 0.3137 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 1339 | 561.5800 | 1.0240 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 1207 | -3654.4060 | 0.7822 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 1050 | 212.3300 | 1.0083 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 999 | -5119.5980 | 0.7313 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 1339 | -6433.8780 | 0.5223 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 1207 | -7450.4110 | 0.3466 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 1050 | -5239.4970 | 0.6258 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 999 | -5415.4100 | 0.4674 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 1339 | -4722.8500 | 0.7191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 1207 | -6472.8320 | 0.5120 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 1050 | -5146.3230 | 0.7314 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 999 | -5129.8820 | 0.6006 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 1339 | -3478.2910 | 0.8209 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 1207 | -6472.0240 | 0.5642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 1050 | -3970.9080 | 0.8158 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 999 | -4212.6560 | 0.6983 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 46 | 514.5638 | 2.3259 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 54 | 466.8011 | 1.9405 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 46 | 75.5250 | 1.0965 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 39 | -200.6045 | 0.5312 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 46 | -100.9390 | 0.7013 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 54 | 61.4180 | 1.1480 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 46 | -29.2000 | 0.9469 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 39 | -151.0540 | 0.5344 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 46 | 421.5090 | 1.8028 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 54 | 382.6660 | 1.6066 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 46 | 483.8240 | 1.5473 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 39 | -361.1960 | 0.3977 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 46 | -95.1431 | 0.6089 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 54 | -286.1476 | 0.2356 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 46 | -445.7236 | 0.3023 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 39 | -323.8132 | 0.0931 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 46 | -41.9246 | 0.8768 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 54 | -151.7078 | 0.6255 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 46 | -466.3500 | 0.3791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 39 | -239.9614 | 0.3283 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 46 | 377.5790 | 1.6738 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 54 | 284.4880 | 1.3486 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 46 | 1203.5060 | 2.0005 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 39 | -71.0320 | 0.9015 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 46 | 117.2190 | 1.3883 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 54 | 94.0080 | 1.2385 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 46 | -402.9500 | 0.5630 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 39 | 74.0640 | 1.2019 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 46 | 125.8290 | 1.3102 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 54 | 163.5860 | 1.4490 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 46 | 49.8820 | 1.0543 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 39 | 62.2880 | 1.1111 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 46 | 412.8690 | 1.9446 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 54 | 241.5080 | 1.4811 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 46 | 526.5840 | 1.5663 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 39 | -9.3860 | 0.9809 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2020 | 43 | 460.5505 | 2.2098 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2021 | 48 | 481.0221 | 2.0437 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2022 | 43 | 119.4874 | 1.1617 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2023 | 34 | -198.3779 | 0.4886 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2020 | 43 | -128.4190 | 0.6003 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2021 | 48 | 62.6760 | 1.1597 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2022 | 43 | -8.1700 | 0.9846 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2023 | 34 | -160.7420 | 0.4567 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2020 | 43 | 370.6890 | 1.7205 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2021 | 48 | 400.8920 | 1.6779 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2022 | 43 | 521.4540 | 1.6160 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2023 | 34 | -365.4660 | 0.3539 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 43 | -91.5448 | 0.6104 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 48 | -267.0576 | 0.2269 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 43 | -389.9129 | 0.3313 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 34 | -286.5329 | 0.1039 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 43 | -54.1346 | 0.8373 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 48 | -133.3085 | 0.6353 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 43 | -410.5393 | 0.4095 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 34 | -212.9561 | 0.3380 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 43 | 323.1790 | 1.5840 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 48 | 281.8220 | 1.3584 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 43 | 1263.9760 | 2.1064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 34 | -62.6420 | 0.9064 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 43 | 64.7890 | 1.2194 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 48 | 102.2620 | 1.2793 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 43 | -386.6500 | 0.5686 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 34 | 72.3940 | 1.2177 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 43 | 67.4390 | 1.1695 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 48 | 163.6300 | 1.4936 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 43 | 114.0120 | 1.1335 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 34 | 67.8480 | 1.1342 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 43 | 358.4690 | 1.8335 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 48 | 238.8420 | 1.5058 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 43 | 587.0540 | 1.6752 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 34 | -0.9960 | 0.9977 |

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 2228 | -11731.0152 | 0.4212 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 2304 | -12646.5675 | 0.4532 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 2228 | -11772.0990 | 0.3719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 2304 | -10500.4210 | 0.5002 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 2228 | -10930.6500 | 0.5393 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 2304 | -10734.1880 | 0.6165 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 2228 | -14594.5344 | 0.1357 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 2304 | -14676.5853 | 0.2338 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 2228 | -13385.7596 | 0.2872 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 2304 | -12962.4721 | 0.4044 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 2228 | -2654.1020 | 0.9404 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 2304 | -7359.4850 | 0.8817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 2228 | -11723.8150 | 0.5284 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 2304 | -11593.2880 | 0.6273 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 2228 | -9236.4330 | 0.7018 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 2304 | -11114.4050 | 0.7281 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 2228 | -8277.7430 | 0.7728 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 2304 | -11685.8530 | 0.7661 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 1140 | -6027.0456 | 0.4610 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 1137 | -6520.7589 | 0.4845 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 1140 | -5733.8710 | 0.3970 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 1137 | -4608.2400 | 0.5621 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 1140 | -5242.6930 | 0.5731 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 1137 | -5565.0380 | 0.6162 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 1140 | -7614.8892 | 0.1746 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 1137 | -7518.6480 | 0.2758 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 1140 | -7068.1179 | 0.3351 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 1137 | -6260.1228 | 0.4792 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 1140 | -156.8920 | 0.9928 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 1137 | -2959.4030 | 0.9065 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 1140 | -6052.6650 | 0.5186 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 1137 | -5118.9140 | 0.6630 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 1140 | -4689.0240 | 0.6984 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 1137 | -5518.5860 | 0.7345 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 1140 | -3508.0120 | 0.8065 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 1137 | -4709.1230 | 0.8135 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 75 | 208.0589 | 1.2724 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 30 | -338.0217 | 0.2375 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 75 | 258.8720 | 1.4592 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 30 | -300.5790 | 0.0000 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 75 | 670.2050 | 1.7941 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 30 | -328.8070 | 0.3909 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 75 | -432.0324 | 0.2724 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 30 | -176.3121 | 0.3194 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 75 | -250.1049 | 0.6142 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 30 | -290.7230 | 0.2255 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 75 | 1162.9050 | 2.5072 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 30 | 174.1860 | 1.4193 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 75 | 181.8140 | 1.2876 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 30 | -236.6370 | 0.2791 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 75 | 549.6520 | 1.7945 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 30 | -193.0400 | 0.4891 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 75 | 668.0010 | 1.8299 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 30 | -126.7650 | 0.7470 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2024 | 66 | 194.8131 | 1.2690 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S1 | 2025 | 28 | -311.9815 | 0.2523 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2024 | 66 | 240.4450 | 1.4543 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | S2 | 2025 | 28 | -286.6770 | 0.0000 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2024 | 66 | 654.6540 | 1.8117 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | flip | 2025 | 28 | -298.7270 | 0.4140 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 66 | -393.8652 | 0.2840 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 28 | -172.6876 | 0.3098 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 66 | -219.7674 | 0.6305 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 28 | -264.6828 | 0.2423 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 66 | 1158.4790 | 2.6022 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 28 | 198.8690 | 1.5089 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 66 | 180.6300 | 1.2988 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 28 | -197.5360 | 0.3168 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 66 | 526.0690 | 1.8010 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 28 | -172.6370 | 0.5170 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 66 | 663.1750 | 1.8763 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 28 | -102.0820 | 0.7857 |

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 8975 | -17471.3160 | 0.8962 | 4532 | -10013.5870 | 0.9062 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 4595 | -8000.0940 | 0.9056 | 2277 | -3116.2950 | 0.9418 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | time_108 | 185 | 1794.5410 | 1.5437 | 105 | 1337.0910 | 2.1264 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | time_108 | 168 | 1806.3350 | 1.5732 | 94 | 1357.3480 | 2.2186 |

#### Per-row MFE/MAE (selection window)

| concept | dir | session | year | minutes | trades | MFE mean | MFE median | MFE p90 | MAE mean | MAE median | MAE p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 36 | 2556 | 1.6794 | 1.3607 | 3.4090 | 1.7303 | 1.1873 | 3.7765 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 36 | 2472 | 1.5728 | 1.1644 | 3.3232 | 1.6581 | 1.1795 | 3.5799 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 36 | 2070 | 1.7087 | 1.3900 | 3.6204 | 1.6442 | 1.0950 | 3.4651 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 36 | 1877 | 1.6062 | 1.2230 | 3.4597 | 1.5735 | 0.9869 | 3.5627 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 108 | 2556 | 3.0068 | 2.3048 | 6.4012 | 2.9108 | 1.9620 | 6.6350 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 108 | 2472 | 2.6413 | 2.0453 | 5.8763 | 2.6376 | 1.8626 | 5.9125 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 108 | 2070 | 2.9863 | 2.3063 | 6.5135 | 2.6089 | 1.6329 | 5.5176 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 108 | 1877 | 2.5876 | 1.8519 | 5.5444 | 2.4562 | 1.4778 | 6.0220 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 36 | 1339 | 1.6776 | 1.3534 | 3.3701 | 1.7274 | 1.1868 | 3.7555 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 36 | 1207 | 1.5643 | 1.1644 | 3.3232 | 1.6394 | 1.2040 | 3.5378 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 36 | 1050 | 1.7147 | 1.4108 | 3.6375 | 1.6922 | 1.1005 | 3.4684 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 36 | 999 | 1.6282 | 1.2021 | 3.5335 | 1.5462 | 0.9772 | 3.5750 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 108 | 1339 | 3.0308 | 2.2823 | 6.5797 | 2.9184 | 1.9592 | 6.5730 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 108 | 1207 | 2.5887 | 2.0091 | 5.6999 | 2.6208 | 1.8626 | 5.8115 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 108 | 1050 | 2.9859 | 2.3100 | 6.3191 | 2.5961 | 1.6670 | 5.4035 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 108 | 999 | 2.5951 | 1.8943 | 5.4164 | 2.4480 | 1.4513 | 5.9711 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2020 | 36 | 46 | 1.8601 | 1.8277 | 3.3868 | 1.4712 | 0.9377 | 3.0802 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2021 | 36 | 54 | 1.8343 | 1.6717 | 3.4358 | 1.4364 | 0.9756 | 3.6038 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2022 | 36 | 46 | 1.6696 | 1.2023 | 3.7690 | 1.6178 | 1.2920 | 3.3027 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2023 | 36 | 39 | 2.2895 | 1.2848 | 4.1966 | 1.3700 | 0.8402 | 3.2799 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2020 | 108 | 46 | 2.8048 | 2.5050 | 6.4046 | 2.6608 | 1.0216 | 8.8960 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2021 | 108 | 54 | 2.9222 | 2.3586 | 6.0022 | 2.1937 | 1.2594 | 5.4189 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2022 | 108 | 46 | 3.0790 | 1.8025 | 7.6317 | 2.2780 | 1.6180 | 4.1247 |
| reject_up_vwap_eq_trend2 | 1 | New York afternoon | 2023 | 108 | 39 | 2.8195 | 1.7331 | 5.2596 | 2.9437 | 0.9577 | 8.5414 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2020 | 36 | 43 | 1.7748 | 1.4664 | 3.3330 | 1.5505 | 0.9806 | 3.0802 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2021 | 36 | 48 | 1.8958 | 1.6810 | 4.7181 | 1.5523 | 1.1738 | 3.6444 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2022 | 36 | 43 | 1.7346 | 1.3817 | 3.7690 | 1.6726 | 1.2920 | 3.3027 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2023 | 36 | 34 | 2.3801 | 1.3912 | 4.1966 | 1.4466 | 0.8690 | 3.2799 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2020 | 108 | 43 | 2.7833 | 2.4679 | 6.3934 | 2.8232 | 1.1013 | 8.8960 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2021 | 108 | 48 | 3.1149 | 2.6064 | 6.5066 | 2.3887 | 1.8946 | 7.0415 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2022 | 108 | 43 | 3.2424 | 1.9356 | 7.6317 | 2.3762 | 1.6180 | 4.1247 |
| reject_up_vwap_eq_trend2_prev | 1 | New York afternoon | 2023 | 108 | 34 | 2.9881 | 1.7938 | 5.2596 | 3.2457 | 1.3761 | 8.5414 |

## NSXUSD 5m

### Cost 4.0 (eligible keys: 5)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2020 | 96 | -780.5677 | 0.2194 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2021 | 104 | -173.1775 | 0.7717 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2022 | 101 | -273.5726 | 0.7290 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2023 | 108 | -314.0653 | 0.5960 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2020 | 96 | -604.4910 | 0.1936 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2021 | 104 | -52.8860 | 0.9139 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2022 | 101 | -403.5380 | 0.3917 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2023 | 108 | -191.4920 | 0.6643 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2020 | 96 | -1073.2340 | 0.1931 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2021 | 104 | -241.7200 | 0.7436 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2022 | 101 | -84.3060 | 0.9355 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2023 | 108 | -181.4620 | 0.8175 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2020 | 96 | -609.6007 | 0.1817 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2021 | 104 | -405.0540 | 0.2057 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2022 | 101 | -411.5300 | 0.3320 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2023 | 108 | -571.0442 | 0.0514 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2020 | 96 | -611.9375 | 0.2737 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2021 | 104 | -328.5282 | 0.4362 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2022 | 101 | -448.0931 | 0.4458 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2023 | 108 | -616.6538 | 0.1097 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2020 | 96 | -400.2340 | 0.7649 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2021 | 104 | -239.9700 | 0.7656 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2022 | 101 | 466.6820 | 1.2679 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2023 | 108 | -247.7180 | 0.7736 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2020 | 96 | -459.0040 | 0.4984 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2021 | 104 | -290.1500 | 0.4679 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2022 | 101 | -423.3580 | 0.5070 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2023 | 108 | -582.0940 | 0.1803 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2020 | 96 | -489.9040 | 0.5940 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2021 | 104 | -109.8280 | 0.8189 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2022 | 101 | 118.4320 | 1.1334 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2023 | 108 | -523.3600 | 0.3892 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2020 | 96 | -822.5340 | 0.4657 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2021 | 104 | -146.8120 | 0.7877 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2022 | 101 | 245.4440 | 1.2502 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2023 | 108 | -373.6460 | 0.5403 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2020 | 117 | 1423.4958 | 1.8466 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2021 | 126 | 87.3843 | 1.0476 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2022 | 187 | -813.6722 | 0.7571 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2023 | 114 | 604.0841 | 1.3955 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2020 | 117 | 646.1680 | 1.4663 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2021 | 126 | -113.2640 | 0.9226 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2022 | 187 | -1049.5900 | 0.5869 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2023 | 114 | 110.8760 | 1.0984 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2020 | 117 | 1018.0850 | 1.4082 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2021 | 126 | 80.6360 | 1.0296 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2022 | 187 | -1434.4540 | 0.6865 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2023 | 114 | 526.8240 | 1.2607 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2020 | 117 | -732.6407 | 0.4260 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2021 | 126 | -851.8089 | 0.4414 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2022 | 187 | -547.1537 | 0.7710 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2023 | 114 | -556.6668 | 0.5242 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2020 | 117 | -600.9964 | 0.6042 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2021 | 126 | -474.9703 | 0.7231 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2022 | 187 | -860.1733 | 0.7344 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2023 | 114 | -349.3066 | 0.7483 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2020 | 117 | -182.9520 | 0.9549 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2021 | 126 | -767.3180 | 0.8195 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2022 | 187 | 604.1080 | 1.0754 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2023 | 114 | -870.9460 | 0.7753 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2020 | 117 | -1210.6030 | 0.4996 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2021 | 126 | -710.0940 | 0.6912 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2022 | 187 | -991.0120 | 0.7435 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2023 | 114 | -522.2160 | 0.7105 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2020 | 117 | -755.0080 | 0.7367 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2021 | 126 | -728.6720 | 0.7523 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2022 | 187 | -472.4940 | 0.9101 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2023 | 114 | -697.1180 | 0.7252 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2020 | 117 | -349.9200 | 0.8834 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2021 | 126 | -1029.9040 | 0.7176 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2022 | 187 | 363.9080 | 1.0646 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2023 | 114 | -403.6400 | 0.8515 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 285 | -86.6718 | 0.9716 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 212 | -192.1024 | 0.8953 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 183 | 75.5592 | 1.0350 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 173 | 236.7075 | 1.1723 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 285 | 51.9750 | 1.0233 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 212 | -531.4120 | 0.6728 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 183 | -876.0760 | 0.5047 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 173 | -135.7560 | 0.8888 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 285 | 197.3980 | 1.0466 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 212 | -91.2920 | 0.9619 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 183 | 416.0240 | 1.1264 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 173 | -259.2060 | 0.8777 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 285 | -1317.0211 | 0.3940 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 212 | -643.4599 | 0.4822 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 183 | -297.5977 | 0.7875 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 173 | -655.5710 | 0.3553 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 285 | -1314.0705 | 0.4987 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 212 | -734.4033 | 0.5330 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 183 | -301.5299 | 0.8362 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 173 | -332.4985 | 0.7050 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 285 | 4035.3800 | 1.8006 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 212 | -1029.5660 | 0.7516 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 183 | 1084.0980 | 1.2675 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 173 | 869.2800 | 1.2806 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 285 | -919.2180 | 0.7188 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 212 | -797.5160 | 0.6148 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 183 | 145.1000 | 1.0703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 173 | -236.0820 | 0.8378 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 285 | 182.9900 | 1.0481 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 212 | -1107.8400 | 0.6112 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 183 | -310.0340 | 0.9107 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 173 | -161.4020 | 0.9196 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 285 | 1115.8250 | 1.2467 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 212 | -1379.4820 | 0.6053 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 183 | -49.4620 | 0.9869 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 173 | 285.0660 | 1.1304 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 1487 | -3099.3137 | 0.7261 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 1441 | -5888.8732 | 0.4260 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 1225 | -4913.1994 | 0.6034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1034 | -2215.9240 | 0.7244 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 1487 | -4811.1460 | 0.5466 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 1441 | -5803.0880 | 0.3750 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 1225 | -6212.1180 | 0.4719 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1034 | -2828.7160 | 0.5994 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 1487 | -3174.7420 | 0.7821 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 1441 | -5923.4260 | 0.5254 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 1225 | -5696.5200 | 0.6738 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1034 | -1620.5820 | 0.8346 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 1487 | -5892.8175 | 0.3618 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 1441 | -6438.5668 | 0.2396 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 1225 | -5906.1591 | 0.4115 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1034 | -3936.7547 | 0.3709 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 1487 | -4625.5904 | 0.5646 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 1441 | -6022.9073 | 0.3817 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 1225 | -5150.4597 | 0.5650 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1034 | -3556.2899 | 0.5272 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 1487 | 1936.6160 | 1.0735 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 1441 | -2613.1260 | 0.8646 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 1225 | 4304.7840 | 1.1498 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1034 | -1411.1240 | 0.9252 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 1487 | -4289.6660 | 0.6880 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 1441 | -5701.2650 | 0.5143 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 1225 | -4706.5610 | 0.7072 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1034 | -3139.8720 | 0.6686 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 1487 | -3111.7860 | 0.8278 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 1441 | -5370.7800 | 0.6393 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 1225 | -2119.5890 | 0.8973 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1034 | -2875.6360 | 0.7758 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 1487 | -2819.7640 | 0.8682 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 1441 | -5758.5560 | 0.6637 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 1225 | -380.4150 | 0.9829 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1034 | -1892.0420 | 0.8642 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 772 | -971.5991 | 0.8468 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 751 | -2874.3227 | 0.5074 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 694 | -3613.2434 | 0.5447 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 591 | -1214.4098 | 0.7588 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 772 | -2357.4930 | 0.5497 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 751 | -2897.0820 | 0.4023 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 694 | -4205.0860 | 0.3771 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 591 | -2069.7740 | 0.5000 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 772 | -1081.6630 | 0.8574 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 751 | -3010.0360 | 0.5559 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 694 | -3679.6130 | 0.6363 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 591 | -1238.5020 | 0.7887 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 772 | -2936.3816 | 0.4383 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 751 | -3337.4229 | 0.2989 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 694 | -3313.9912 | 0.4867 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 591 | -2026.5509 | 0.4710 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 772 | -2003.4183 | 0.6718 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 751 | -3073.2275 | 0.4554 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 694 | -3029.9860 | 0.6151 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 591 | -1865.6405 | 0.6132 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 772 | 1615.5540 | 1.1191 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 751 | -1368.7080 | 0.8628 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 694 | 1785.3950 | 1.1129 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 591 | -1380.2820 | 0.8739 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 772 | -2041.8040 | 0.7008 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 751 | -2976.1130 | 0.5256 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 694 | -3355.6480 | 0.6318 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 591 | -1577.5620 | 0.6882 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 772 | -1105.9120 | 0.8789 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 751 | -3076.6200 | 0.6202 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 694 | -1432.2830 | 0.8709 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 591 | -1429.8080 | 0.7934 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 772 | -609.8300 | 0.9415 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 751 | -3224.3140 | 0.6524 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 694 | 30.1320 | 1.0026 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 591 | -798.7480 | 0.8937 |

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2024 | 77 | -200.6831 | 0.6797 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2025 | 87 | 94.7493 | 1.0943 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2024 | 77 | -97.7180 | 0.8027 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2025 | 87 | -184.8870 | 0.7275 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2024 | 77 | -595.3960 | 0.4291 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2025 | 87 | -132.3660 | 0.8983 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2024 | 77 | -359.6696 | 0.1955 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2025 | 87 | -375.1424 | 0.4241 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2024 | 77 | -298.0028 | 0.4037 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2025 | 87 | -225.4983 | 0.7134 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2024 | 77 | -93.6860 | 0.9088 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2025 | 87 | 3.5570 | 1.0025 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2024 | 77 | -405.1200 | 0.3289 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2025 | 87 | -361.4840 | 0.5954 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2024 | 77 | -496.3050 | 0.3850 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2025 | 87 | -687.5060 | 0.4763 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2024 | 77 | -384.1460 | 0.5658 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2025 | 87 | -531.6620 | 0.5860 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2024 | 147 | -1693.5824 | 0.3059 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2025 | 145 | -725.3158 | 0.7589 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2024 | 147 | -1165.9580 | 0.2355 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2025 | 145 | -113.5180 | 0.9404 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2024 | 147 | -1849.9550 | 0.4234 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2025 | 145 | -187.7420 | 0.9509 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2024 | 147 | -1149.2062 | 0.3795 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2025 | 145 | -72.4997 | 0.9637 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2024 | 147 | -1165.3278 | 0.4668 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2025 | 145 | 217.6441 | 1.0822 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2024 | 147 | -1988.5210 | 0.6569 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2025 | 145 | 2061.3810 | 1.3443 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2024 | 147 | -612.0930 | 0.7569 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2025 | 145 | 1499.8530 | 1.5497 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2024 | 147 | -1149.8000 | 0.7102 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2025 | 145 | 1304.1930 | 1.3591 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2024 | 147 | -1706.6050 | 0.6284 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2025 | 145 | 1076.1050 | 1.2280 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 210 | -686.5802 | 0.6910 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 208 | 1461.2355 | 1.5539 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 210 | -680.8650 | 0.6235 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 208 | 1882.3310 | 1.9224 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 210 | -796.0650 | 0.7467 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 208 | 1463.1980 | 1.3339 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 210 | -925.2895 | 0.4178 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 208 | -1171.0805 | 0.4302 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 210 | -1033.4981 | 0.4717 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 208 | -761.7891 | 0.6677 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 210 | -92.7630 | 0.9763 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 208 | 540.0730 | 1.0708 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 210 | -433.9540 | 0.7681 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 208 | 501.3210 | 1.1886 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 210 | -296.0720 | 0.8875 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 208 | 1435.2390 | 1.3913 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 210 | -151.5270 | 0.9520 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 208 | 1708.5780 | 1.3599 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 1253 | -3766.9299 | 0.6516 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 1309 | -810.7920 | 0.9417 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 1253 | -3711.6370 | 0.6133 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 1309 | -887.6600 | 0.9251 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 1253 | -3041.4550 | 0.7845 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 1309 | 1653.8610 | 1.0892 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 1253 | -6244.6531 | 0.3031 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 1309 | -4951.0134 | 0.5033 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 1253 | -5304.0942 | 0.4831 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 1309 | -2641.6070 | 0.7734 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 1253 | -1612.0790 | 0.9348 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 1309 | 2062.6060 | 1.0620 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 1253 | -2900.0840 | 0.7617 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 1309 | -3512.8540 | 0.7885 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 1253 | -3295.2800 | 0.8022 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 1309 | -2309.4720 | 0.9000 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 1253 | -3819.4410 | 0.8050 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 1309 | -3987.7540 | 0.8581 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 661 | -1565.6655 | 0.7478 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 694 | -917.3826 | 0.8956 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 661 | -1346.0300 | 0.7237 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 694 | -1330.6200 | 0.8020 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 661 | -1164.9880 | 0.8466 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 694 | 1971.5390 | 1.1881 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 661 | -3352.2941 | 0.3541 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 694 | -1988.0668 | 0.6552 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 661 | -2756.7589 | 0.5438 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 694 | -312.7854 | 0.9550 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 661 | -244.7430 | 0.9808 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 694 | 2118.9610 | 1.1238 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 661 | -1548.2930 | 0.7563 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 694 | -1449.3470 | 0.8391 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 661 | -1971.2230 | 0.7756 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 694 | -569.6680 | 0.9548 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 661 | -1717.0830 | 0.8264 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 694 | -1703.0250 | 0.8882 |

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 409 | -421.2400 | 0.9243 | 164 | -90.1290 | 0.9628 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 544 | 1301.2920 | 1.1550 | 292 | -2418.8982 | 0.5560 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 853 | 4959.1920 | 1.3036 | 418 | 447.3100 | 1.0387 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 5187 | 2217.1500 | 1.0238 | 2562 | 450.5270 | 1.0078 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2808 | 651.9590 | 1.0130 | 1355 | 1874.2180 | 1.0628 |

#### Per-row MFE/MAE (selection window)

| concept | dir | session | year | minutes | trades | MFE mean | MFE median | MFE p90 | MAE mean | MAE median | MAE p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | 2020 | 36 | 96 | 1.3249 | 0.9719 | 2.9385 | 1.4717 | 1.2994 | 2.4576 |
| reject_down_avwap_eq_prev | -1 | Asia | 2021 | 36 | 104 | 1.8893 | 1.4250 | 4.2108 | 1.3104 | 0.9876 | 2.7565 |
| reject_down_avwap_eq_prev | -1 | Asia | 2022 | 36 | 101 | 1.7647 | 1.5269 | 3.4416 | 1.3296 | 1.1757 | 2.8826 |
| reject_down_avwap_eq_prev | -1 | Asia | 2023 | 36 | 108 | 1.2860 | 0.9792 | 2.7162 | 1.4907 | 1.0958 | 3.3255 |
| reject_down_avwap_eq_prev | -1 | Asia | 2020 | 108 | 96 | 2.6435 | 1.5044 | 7.6148 | 2.3451 | 1.8437 | 4.5181 |
| reject_down_avwap_eq_prev | -1 | Asia | 2021 | 108 | 104 | 3.2825 | 2.4953 | 5.9363 | 2.5113 | 1.8192 | 5.4750 |
| reject_down_avwap_eq_prev | -1 | Asia | 2022 | 108 | 101 | 3.5472 | 2.2522 | 8.2218 | 2.5654 | 1.9328 | 5.6212 |
| reject_down_avwap_eq_prev | -1 | Asia | 2023 | 108 | 108 | 2.5172 | 1.4026 | 5.6740 | 2.5738 | 1.7467 | 6.4438 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2020 | 36 | 117 | 2.1946 | 1.5892 | 4.7019 | 1.8989 | 1.6009 | 3.6514 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2021 | 36 | 126 | 2.3002 | 1.7739 | 4.5847 | 2.2597 | 1.7670 | 4.6003 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2022 | 36 | 187 | 2.1680 | 1.6571 | 4.6956 | 2.1358 | 1.6140 | 4.5691 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2023 | 36 | 114 | 2.4865 | 1.7039 | 6.2232 | 2.3244 | 1.6562 | 4.9276 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2020 | 108 | 117 | 4.1530 | 2.7037 | 9.3963 | 2.8901 | 2.3592 | 5.9627 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2021 | 108 | 126 | 3.5428 | 2.3843 | 7.2676 | 3.6250 | 3.0276 | 7.4087 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2022 | 108 | 187 | 4.0822 | 2.9274 | 9.5425 | 3.3225 | 2.2875 | 7.8876 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2023 | 108 | 114 | 3.9908 | 2.2640 | 9.7547 | 3.8192 | 2.7455 | 8.0376 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2020 | 36 | 285 | 1.3243 | 1.1293 | 2.5071 | 1.4278 | 1.0202 | 2.9506 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2021 | 36 | 212 | 1.3233 | 1.1449 | 2.4674 | 1.3943 | 0.8178 | 3.3709 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2022 | 36 | 183 | 1.5036 | 1.3044 | 2.7896 | 1.3192 | 0.7396 | 2.6655 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2023 | 36 | 173 | 1.3243 | 1.0883 | 2.5959 | 1.2775 | 0.7584 | 3.4049 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2020 | 108 | 285 | 2.3534 | 1.7228 | 4.7335 | 2.2929 | 1.7055 | 5.3831 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2021 | 108 | 212 | 2.0804 | 1.6006 | 4.5119 | 2.2784 | 0.9476 | 5.8242 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2022 | 108 | 183 | 2.4709 | 2.1078 | 4.9212 | 1.9032 | 1.1390 | 3.6934 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2023 | 108 | 173 | 2.1551 | 1.5144 | 4.4209 | 1.9362 | 0.9348 | 5.3380 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 36 | 1487 | 1.3275 | 1.0942 | 2.7201 | 1.3911 | 0.9338 | 3.1475 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 36 | 1441 | 1.2416 | 0.9346 | 2.6280 | 1.2961 | 0.9383 | 2.8007 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 36 | 1225 | 1.3303 | 1.0928 | 2.7921 | 1.2995 | 0.8742 | 2.6739 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 36 | 1034 | 1.2710 | 1.0033 | 2.6678 | 1.2859 | 0.8057 | 2.9888 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 108 | 1487 | 2.2959 | 1.7832 | 4.9108 | 2.2525 | 1.4902 | 5.1942 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 108 | 1441 | 2.0009 | 1.5546 | 4.4613 | 2.0105 | 1.3851 | 4.6467 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 108 | 1225 | 2.2639 | 1.7798 | 4.8725 | 1.9554 | 1.2319 | 4.0751 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 108 | 1034 | 1.9725 | 1.4484 | 4.1655 | 1.9120 | 1.1368 | 4.9042 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 36 | 772 | 1.3190 | 1.0574 | 2.7316 | 1.3597 | 0.9411 | 3.1390 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 36 | 751 | 1.2495 | 0.9313 | 2.6466 | 1.3495 | 1.0232 | 2.8177 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 36 | 694 | 1.2978 | 1.0785 | 2.6924 | 1.3404 | 0.9270 | 2.7333 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 36 | 591 | 1.3011 | 1.0188 | 2.6814 | 1.2695 | 0.8263 | 2.8810 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 108 | 772 | 2.3137 | 1.7343 | 5.1434 | 2.3016 | 1.4752 | 5.3490 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 108 | 751 | 2.0169 | 1.5765 | 4.6313 | 2.1098 | 1.5222 | 4.6486 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 108 | 694 | 2.2351 | 1.7659 | 4.7403 | 1.9780 | 1.3060 | 4.1749 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 108 | 591 | 1.9636 | 1.4457 | 4.1046 | 1.9422 | 1.1847 | 4.9042 |

### Cost 6.0 (eligible keys: 5)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2020 | 96 | -972.5677 | 0.1758 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2021 | 104 | -381.1775 | 0.5974 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2022 | 101 | -475.5726 | 0.6002 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2023 | 108 | -530.0653 | 0.4585 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2020 | 96 | -796.4910 | 0.1523 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2021 | 104 | -260.8860 | 0.6789 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2022 | 101 | -605.5380 | 0.2921 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2023 | 108 | -407.4920 | 0.4738 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2020 | 96 | -1265.2340 | 0.1599 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2021 | 104 | -449.7200 | 0.6004 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2022 | 101 | -286.3060 | 0.8060 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2023 | 108 | -397.4620 | 0.6642 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2020 | 96 | -801.6007 | 0.1145 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2021 | 104 | -613.0540 | 0.0924 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2022 | 101 | -613.5300 | 0.1877 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2023 | 108 | -787.0442 | 0.0188 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2020 | 96 | -803.9375 | 0.1969 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2021 | 104 | -536.5282 | 0.2639 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2022 | 101 | -650.0931 | 0.3183 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2023 | 108 | -832.6538 | 0.0555 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2020 | 96 | -592.2340 | 0.6762 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2021 | 104 | -447.9700 | 0.6128 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2022 | 101 | 264.6820 | 1.1420 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2023 | 108 | -463.7180 | 0.6230 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2020 | 96 | -651.0040 | 0.3799 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2021 | 104 | -498.1500 | 0.2784 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2022 | 101 | -625.3580 | 0.3720 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2023 | 108 | -798.0940 | 0.1095 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2020 | 96 | -681.9040 | 0.4922 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2021 | 104 | -317.8280 | 0.5727 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2022 | 101 | -83.5680 | 0.9163 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2023 | 108 | -739.3600 | 0.2789 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2020 | 96 | -1014.5340 | 0.3950 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2021 | 104 | -354.8120 | 0.5674 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2022 | 101 | 43.4440 | 1.0400 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2023 | 108 | -589.6460 | 0.3842 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2020 | 117 | 1189.4958 | 1.6349 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2021 | 126 | -164.6157 | 0.9198 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2022 | 187 | -1187.6722 | 0.6767 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2023 | 114 | 376.0841 | 1.2185 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2020 | 117 | 412.1680 | 1.2596 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2021 | 126 | -365.2640 | 0.7842 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2022 | 187 | -1423.5900 | 0.5069 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2023 | 114 | -117.1240 | 0.9123 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2020 | 117 | 784.0850 | 1.2934 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2021 | 126 | -171.3640 | 0.9415 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2022 | 187 | -1808.4540 | 0.6278 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2023 | 114 | 298.8240 | 1.1355 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2020 | 117 | -966.6407 | 0.3225 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2021 | 126 | -1103.8089 | 0.3485 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2022 | 187 | -921.1537 | 0.6478 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2023 | 114 | -784.6668 | 0.4054 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2020 | 117 | -834.9964 | 0.5042 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2021 | 126 | -726.9703 | 0.6154 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2022 | 187 | -1234.1733 | 0.6480 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2023 | 114 | -577.3066 | 0.6274 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2020 | 117 | -416.9520 | 0.9002 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2021 | 126 | -1019.3180 | 0.7679 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2022 | 187 | 230.1080 | 1.0281 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2023 | 114 | -1098.9460 | 0.7262 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2020 | 117 | -1444.6030 | 0.4340 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2021 | 126 | -962.0940 | 0.6080 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2022 | 187 | -1365.0120 | 0.6646 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2023 | 114 | -750.2160 | 0.6140 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2020 | 117 | -989.0080 | 0.6709 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2021 | 126 | -980.6720 | 0.6824 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2022 | 187 | -846.4940 | 0.8443 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2023 | 114 | -925.1180 | 0.6521 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2020 | 117 | -583.9200 | 0.8132 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2021 | 126 | -1281.9040 | 0.6612 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2022 | 187 | -10.0920 | 0.9983 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2023 | 114 | -631.6400 | 0.7784 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2020 | 285 | -656.6718 | 0.8137 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2021 | 212 | -616.1024 | 0.7178 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2022 | 183 | -290.4408 | 0.8819 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2023 | 173 | -109.2925 | 0.9337 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2020 | 285 | -518.0250 | 0.8109 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2021 | 212 | -955.4120 | 0.5218 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2022 | 183 | -1242.0760 | 0.4115 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2023 | 173 | -481.7560 | 0.6828 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2020 | 285 | -372.6020 | 0.9202 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2021 | 212 | -515.2920 | 0.8097 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2022 | 183 | 50.0240 | 1.0141 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2023 | 173 | -605.2060 | 0.7453 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2020 | 285 | -1887.0211 | 0.2703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2021 | 212 | -1067.4599 | 0.3055 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2022 | 183 | -663.5977 | 0.5897 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2023 | 173 | -1001.5710 | 0.2049 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2020 | 285 | -1884.0705 | 0.3798 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2021 | 212 | -1158.4033 | 0.3809 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2022 | 183 | -667.5299 | 0.6811 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2023 | 173 | -678.4985 | 0.4995 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2020 | 285 | 3465.3800 | 1.6527 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2021 | 212 | -1453.5660 | 0.6661 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2022 | 183 | 718.0980 | 1.1703 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2023 | 173 | 523.2800 | 1.1608 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2020 | 285 | -1489.2180 | 0.5878 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2021 | 212 | -1221.5160 | 0.4734 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2022 | 183 | -220.9000 | 0.9015 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2023 | 173 | -582.0820 | 0.6455 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2020 | 285 | -387.0100 | 0.9055 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2021 | 212 | -1531.8400 | 0.5011 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2022 | 183 | -676.0340 | 0.8140 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2023 | 173 | -507.4020 | 0.7675 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2020 | 285 | 545.8250 | 1.1132 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2021 | 212 | -1803.4820 | 0.5156 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2022 | 183 | -415.4620 | 0.8940 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2023 | 173 | -60.9340 | 0.9740 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2020 | 1487 | -6073.3137 | 0.5581 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2021 | 1441 | -8770.8732 | 0.3093 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2022 | 1225 | -7363.1994 | 0.4883 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2023 | 1034 | -4283.9240 | 0.5600 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2020 | 1487 | -7785.1460 | 0.4101 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2021 | 1441 | -8685.0880 | 0.2652 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2022 | 1225 | -8662.1180 | 0.3763 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2023 | 1034 | -4896.7160 | 0.4474 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2020 | 1487 | -6148.7420 | 0.6334 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2021 | 1441 | -8805.4260 | 0.4019 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2022 | 1225 | -8146.5200 | 0.5755 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2023 | 1034 | -3688.5820 | 0.6739 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2020 | 1487 | -8866.8175 | 0.2270 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2021 | 1441 | -9320.5668 | 0.1344 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2022 | 1225 | -8356.1591 | 0.2889 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2023 | 1034 | -6004.7547 | 0.2226 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2020 | 1487 | -7599.5904 | 0.4069 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2021 | 1441 | -8904.9073 | 0.2561 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2022 | 1225 | -7600.4597 | 0.4434 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2023 | 1034 | -5624.2899 | 0.3759 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2020 | 1487 | -1037.3840 | 0.9628 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2021 | 1441 | -5495.1260 | 0.7369 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2022 | 1225 | 1854.7840 | 1.0621 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2023 | 1034 | -3479.1240 | 0.8257 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2020 | 1487 | -7263.6660 | 0.5316 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2021 | 1441 | -8583.2650 | 0.3703 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2022 | 1225 | -7156.5610 | 0.5897 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2023 | 1034 | -5207.8720 | 0.5132 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2020 | 1487 | -6085.7860 | 0.6910 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2021 | 1441 | -8252.7800 | 0.5034 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2022 | 1225 | -4569.5890 | 0.7913 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2023 | 1034 | -4943.6360 | 0.6470 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2020 | 1487 | -5793.7640 | 0.7480 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2021 | 1441 | -8640.5560 | 0.5407 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2022 | 1225 | -2830.4150 | 0.8792 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2023 | 1034 | -3960.0420 | 0.7374 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2020 | 772 | -2515.5991 | 0.6664 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2021 | 751 | -4376.3227 | 0.3804 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2022 | 694 | -5001.2434 | 0.4462 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2023 | 591 | -2396.4098 | 0.5989 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2020 | 772 | -3901.4930 | 0.4072 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2021 | 751 | -4399.0820 | 0.2868 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2022 | 694 | -5593.0860 | 0.2985 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2023 | 591 | -3251.7740 | 0.3721 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2020 | 772 | -2625.6630 | 0.6985 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2021 | 751 | -4512.0360 | 0.4314 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2022 | 694 | -5067.6130 | 0.5428 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2023 | 591 | -2420.5020 | 0.6403 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2020 | 772 | -4480.3816 | 0.2872 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2021 | 751 | -4839.4229 | 0.1744 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2022 | 694 | -4701.9912 | 0.3590 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2023 | 591 | -3208.5509 | 0.2979 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2020 | 772 | -3547.4183 | 0.5040 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2021 | 751 | -4575.2275 | 0.3202 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2022 | 694 | -4417.9860 | 0.5008 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2023 | 591 | -3047.6405 | 0.4583 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2020 | 772 | 71.5540 | 1.0050 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2021 | 751 | -2870.7080 | 0.7347 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2022 | 694 | 397.3950 | 1.0242 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2023 | 591 | -2562.2820 | 0.7786 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2020 | 772 | -3585.8040 | 0.5368 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2021 | 751 | -4478.1130 | 0.3842 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2022 | 694 | -4743.6480 | 0.5208 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2023 | 591 | -2759.5620 | 0.5216 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2020 | 772 | -2649.9120 | 0.7345 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2021 | 751 | -4578.6200 | 0.4921 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2022 | 694 | -2820.2830 | 0.7615 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2023 | 591 | -2611.8080 | 0.6567 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2020 | 772 | -2153.8300 | 0.8089 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2021 | 751 | -4726.3140 | 0.5357 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2022 | 694 | -1357.8680 | 0.8895 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2023 | 591 | -1980.7480 | 0.7576 |

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2024 | 77 | -354.6831 | 0.5399 |
| reject_down_avwap_eq_prev | -1 | Asia | S1 | 2025 | 87 | -79.2507 | 0.9319 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2024 | 77 | -251.7180 | 0.6098 |
| reject_down_avwap_eq_prev | -1 | Asia | S2 | 2025 | 87 | -358.8870 | 0.5750 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2024 | 77 | -749.3960 | 0.3667 |
| reject_down_avwap_eq_prev | -1 | Asia | flip | 2025 | 87 | -306.3660 | 0.7890 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2024 | 77 | -513.6696 | 0.1058 |
| reject_down_avwap_eq_prev | -1 | Asia | target_1R | 2025 | 87 | -549.1424 | 0.2857 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2024 | 77 | -452.0028 | 0.2722 |
| reject_down_avwap_eq_prev | -1 | Asia | target_2R | 2025 | 87 | -399.4983 | 0.5624 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2024 | 77 | -247.6860 | 0.7773 |
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 2025 | 87 | -170.4430 | 0.8856 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2024 | 77 | -559.1200 | 0.2244 |
| reject_down_avwap_eq_prev | -1 | Asia | time_18 | 2025 | 87 | -535.4840 | 0.4731 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2024 | 77 | -650.3050 | 0.2900 |
| reject_down_avwap_eq_prev | -1 | Asia | time_36 | 2025 | 87 | -861.5060 | 0.3974 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2024 | 77 | -538.1460 | 0.4532 |
| reject_down_avwap_eq_prev | -1 | Asia | time_54 | 2025 | 87 | -705.6620 | 0.4961 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2024 | 147 | -1987.5824 | 0.2660 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 2025 | 145 | -1015.3158 | 0.6882 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2024 | 147 | -1459.9580 | 0.1912 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S2 | 2025 | 145 | -403.5180 | 0.8133 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2024 | 147 | -2143.9550 | 0.3808 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | flip | 2025 | 145 | -477.7420 | 0.8819 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2024 | 147 | -1443.2062 | 0.2977 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_1R | 2025 | 145 | -362.4997 | 0.8316 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2024 | 147 | -1459.3278 | 0.3939 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | target_2R | 2025 | 145 | -72.3559 | 0.9745 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2024 | 147 | -2282.5210 | 0.6180 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_108 | 2025 | 145 | 1771.3810 | 1.2880 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2024 | 147 | -906.0930 | 0.6638 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_18 | 2025 | 145 | 1209.8530 | 1.4215 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2024 | 147 | -1443.8000 | 0.6512 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_36 | 2025 | 145 | 1014.1930 | 1.2675 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2024 | 147 | -2000.6050 | 0.5817 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | time_54 | 2025 | 145 | 786.1050 | 1.1613 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2024 | 210 | -1106.5802 | 0.5701 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S1 | 2025 | 208 | 1045.2355 | 1.3486 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2024 | 210 | -1100.8650 | 0.4960 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | S2 | 2025 | 208 | 1466.3310 | 1.6083 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2024 | 210 | -1216.0650 | 0.6489 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | flip | 2025 | 208 | 1047.1980 | 1.2223 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2024 | 210 | -1345.2895 | 0.2837 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_1R | 2025 | 208 | -1587.0805 | 0.3267 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2024 | 210 | -1453.4981 | 0.3603 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | target_2R | 2025 | 208 | -1177.7891 | 0.5485 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2024 | 210 | -512.7630 | 0.8758 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 2025 | 208 | 124.0730 | 1.0158 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2024 | 210 | -853.9540 | 0.5942 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_18 | 2025 | 208 | 85.3210 | 1.0294 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2024 | 210 | -716.0720 | 0.7490 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_36 | 2025 | 208 | 1019.2390 | 1.2622 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2024 | 210 | -571.5270 | 0.8305 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_54 | 2025 | 208 | 1292.5780 | 1.2603 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2024 | 1253 | -6272.9299 | 0.5132 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S1 | 2025 | 1309 | -3428.7920 | 0.7865 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2024 | 1253 | -6217.6370 | 0.4726 |
| reject_up_ema9_trend2 | 1 | New York afternoon | S2 | 2025 | 1309 | -3505.6600 | 0.7513 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2024 | 1253 | -5547.4550 | 0.6534 |
| reject_up_ema9_trend2 | 1 | New York afternoon | flip | 2025 | 1309 | -964.1390 | 0.9529 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2024 | 1253 | -8750.6531 | 0.1882 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_1R | 2025 | 1309 | -7569.0134 | 0.3601 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2024 | 1253 | -7810.0942 | 0.3551 |
| reject_up_ema9_trend2 | 1 | New York afternoon | target_2R | 2025 | 1309 | -5259.6070 | 0.6124 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2024 | 1253 | -4118.0790 | 0.8419 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 2025 | 1309 | -555.3940 | 0.9840 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2024 | 1253 | -5406.0840 | 0.6029 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_18 | 2025 | 1309 | -6130.8540 | 0.6627 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2024 | 1253 | -5801.2800 | 0.6788 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_36 | 2025 | 1309 | -4927.4720 | 0.7994 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2024 | 1253 | -6325.4410 | 0.6987 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_54 | 2025 | 1309 | -6605.7540 | 0.7768 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2024 | 661 | -2887.6655 | 0.6025 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S1 | 2025 | 694 | -2305.3826 | 0.7669 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2024 | 661 | -2668.0300 | 0.5568 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | S2 | 2025 | 694 | -2718.6200 | 0.6567 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2024 | 661 | -2486.9880 | 0.7101 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | flip | 2025 | 694 | 583.5390 | 1.0508 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2024 | 661 | -4674.2941 | 0.2308 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_1R | 2025 | 694 | -3376.0668 | 0.4927 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2024 | 661 | -4078.7589 | 0.4151 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | target_2R | 2025 | 694 | -1700.7854 | 0.7847 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2024 | 661 | -1566.7430 | 0.8834 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2025 | 694 | 730.9610 | 1.0409 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2024 | 661 | -2870.2930 | 0.5971 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_18 | 2025 | 694 | -2837.3470 | 0.7117 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2024 | 661 | -3293.2230 | 0.6553 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_36 | 2025 | 694 | -1957.6680 | 0.8538 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2024 | 661 | -3039.0830 | 0.7145 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_54 | 2025 | 694 | -3091.0250 | 0.8073 |

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | time_108 | 409 | -1239.2400 | 0.7962 | 164 | -418.1290 | 0.8393 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | S1 | 544 | 213.2920 | 1.0229 | 292 | -3002.8982 | 0.4965 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | time_108 | 853 | 3253.1920 | 1.1899 | 418 | -388.6900 | 0.9676 |
| reject_up_ema9_trend2 | 1 | New York afternoon | time_108 | 5187 | -8156.8500 | 0.9172 | 2562 | -4673.4730 | 0.9230 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | time_108 | 2808 | -4964.0410 | 0.9067 | 1355 | -835.7820 | 0.9733 |

#### Per-row MFE/MAE (selection window)

| concept | dir | session | year | minutes | trades | MFE mean | MFE median | MFE p90 | MAE mean | MAE median | MAE p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reject_down_avwap_eq_prev | -1 | Asia | 2020 | 36 | 96 | 1.3249 | 0.9719 | 2.9385 | 1.4717 | 1.2994 | 2.4576 |
| reject_down_avwap_eq_prev | -1 | Asia | 2021 | 36 | 104 | 1.8893 | 1.4250 | 4.2108 | 1.3104 | 0.9876 | 2.7565 |
| reject_down_avwap_eq_prev | -1 | Asia | 2022 | 36 | 101 | 1.7647 | 1.5269 | 3.4416 | 1.3296 | 1.1757 | 2.8826 |
| reject_down_avwap_eq_prev | -1 | Asia | 2023 | 36 | 108 | 1.2860 | 0.9792 | 2.7162 | 1.4907 | 1.0958 | 3.3255 |
| reject_down_avwap_eq_prev | -1 | Asia | 2020 | 108 | 96 | 2.6435 | 1.5044 | 7.6148 | 2.3451 | 1.8437 | 4.5181 |
| reject_down_avwap_eq_prev | -1 | Asia | 2021 | 108 | 104 | 3.2825 | 2.4953 | 5.9363 | 2.5113 | 1.8192 | 5.4750 |
| reject_down_avwap_eq_prev | -1 | Asia | 2022 | 108 | 101 | 3.5472 | 2.2522 | 8.2218 | 2.5654 | 1.9328 | 5.6212 |
| reject_down_avwap_eq_prev | -1 | Asia | 2023 | 108 | 108 | 2.5172 | 1.4026 | 5.6740 | 2.5738 | 1.7467 | 6.4438 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2020 | 36 | 117 | 2.1946 | 1.5892 | 4.7019 | 1.8989 | 1.6009 | 3.6514 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2021 | 36 | 126 | 2.3002 | 1.7739 | 4.5847 | 2.2597 | 1.7670 | 4.6003 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2022 | 36 | 187 | 2.1680 | 1.6571 | 4.6956 | 2.1358 | 1.6140 | 4.5691 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2023 | 36 | 114 | 2.4865 | 1.7039 | 6.2232 | 2.3244 | 1.6562 | 4.9276 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2020 | 108 | 117 | 4.1530 | 2.7037 | 9.3963 | 2.8901 | 2.3592 | 5.9627 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2021 | 108 | 126 | 3.5428 | 2.3843 | 7.2676 | 3.6250 | 3.0276 | 7.4087 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2022 | 108 | 187 | 4.0822 | 2.9274 | 9.5425 | 3.3225 | 2.2875 | 7.8876 |
| reject_down_avwap_eq_trend2_prev | -1 | New York open | 2023 | 108 | 114 | 3.9908 | 2.2640 | 9.7547 | 3.8192 | 2.7455 | 8.0376 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2020 | 36 | 285 | 1.3243 | 1.1293 | 2.5071 | 1.4278 | 1.0202 | 2.9506 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2021 | 36 | 212 | 1.3233 | 1.1449 | 2.4674 | 1.3943 | 0.8178 | 3.3709 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2022 | 36 | 183 | 1.5036 | 1.3044 | 2.7896 | 1.3192 | 0.7396 | 2.6655 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2023 | 36 | 173 | 1.3243 | 1.0883 | 2.5959 | 1.2775 | 0.7584 | 3.4049 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2020 | 108 | 285 | 2.3534 | 1.7228 | 4.7335 | 2.2929 | 1.7055 | 5.3831 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2021 | 108 | 212 | 2.0804 | 1.6006 | 4.5119 | 2.2784 | 0.9476 | 5.8242 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2022 | 108 | 183 | 2.4709 | 2.1078 | 4.9212 | 1.9032 | 1.1390 | 3.6934 |
| reject_up_avwap_eq_trend2 | 1 | New York afternoon | 2023 | 108 | 173 | 2.1551 | 1.5144 | 4.4209 | 1.9362 | 0.9348 | 5.3380 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 36 | 1487 | 1.3275 | 1.0942 | 2.7201 | 1.3911 | 0.9338 | 3.1475 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 36 | 1441 | 1.2416 | 0.9346 | 2.6280 | 1.2961 | 0.9383 | 2.8007 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 36 | 1225 | 1.3303 | 1.0928 | 2.7921 | 1.2995 | 0.8742 | 2.6739 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 36 | 1034 | 1.2710 | 1.0033 | 2.6678 | 1.2859 | 0.8057 | 2.9888 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2020 | 108 | 1487 | 2.2959 | 1.7832 | 4.9108 | 2.2525 | 1.4902 | 5.1942 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2021 | 108 | 1441 | 2.0009 | 1.5546 | 4.4613 | 2.0105 | 1.3851 | 4.6467 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2022 | 108 | 1225 | 2.2639 | 1.7798 | 4.8725 | 1.9554 | 1.2319 | 4.0751 |
| reject_up_ema9_trend2 | 1 | New York afternoon | 2023 | 108 | 1034 | 1.9725 | 1.4484 | 4.1655 | 1.9120 | 1.1368 | 4.9042 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 36 | 772 | 1.3190 | 1.0574 | 2.7316 | 1.3597 | 0.9411 | 3.1390 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 36 | 751 | 1.2495 | 0.9313 | 2.6466 | 1.3495 | 1.0232 | 2.8177 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 36 | 694 | 1.2978 | 1.0785 | 2.6924 | 1.3404 | 0.9270 | 2.7333 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 36 | 591 | 1.3011 | 1.0188 | 2.6814 | 1.2695 | 0.8263 | 2.8810 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2020 | 108 | 772 | 2.3137 | 1.7343 | 5.1434 | 2.3016 | 1.4752 | 5.3490 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2021 | 108 | 751 | 2.0169 | 1.5765 | 4.6313 | 2.1098 | 1.5222 | 4.6486 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2022 | 108 | 694 | 2.2351 | 1.7659 | 4.7403 | 1.9780 | 1.3060 | 4.1749 |
| reject_up_ema9_trend2_prev | 1 | New York afternoon | 2023 | 108 | 591 | 1.9636 | 1.4457 | 4.1046 | 1.9422 | 1.1847 | 4.9042 |

## XAUUSD 3m

### Cost 1.6 (eligible keys: 0)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|

### Cost 2.4 (eligible keys: 0)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|

## XAUUSD 5m

### Cost 1.6 (eligible keys: 0)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|

### Cost 2.4 (eligible keys: 0)

#### selection 2020–2023

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### holdout 2024–2025

| concept | dir | session | exit | year | trades | net | PF |
|---|---|---|---|---|---|---|---|

#### Per-row totals and fixed holdout exit

| concept | dir | session | winner | train trades | train net | train PF | holdout trades | holdout net | holdout PF |
|---|---|---|---|---|---|---|---|---|---|

## Interpretation

Across the 18 instrument/timeframe/cost/row comparisons, 12 selection winners are positive over the full 2020–2023 window and 8 remain positive on the same-exit 2024–2025 holdout.
These are exploratory historical comparisons, not a claim of robustness or a production recommendation. Time exits have no stop-loss; a time winner does not prove downside protection. No exit is enabled by this research.
