# T-417 VWAP validation

Candidate: `ema9_vwap_cross_volume short` on retained 15m NSXUSD bars.
Bars: 133,382; signals: 238; multiple-testing family: 24.

Fixed candidate, next-bar-open short entries, non-overlapping trades, 6-bar horizon, conservative same-bar stop precedence. Costs are 4 price points scaled x1/x1.5/x2. Train is 2020-2023 and holdout is 2024-2025. Five chronological train folds and 100 matched random-entry controls are reported for every variant.

| Variant/cost | Train trades | Train mean R | Holdout trades | Holdout mean R | Holdout PF | Holdout max DD R |
|---|---:|---:|---:|---:|---:|---:|
| time_6|cost_x1 | 159 | 0.455299 | 70 | 0.88227 | 3.8063 | 4.362413 |
| stop_1.0atr|cost_x1 | 162 | 0.619106 | 70 | 0.981428 | 3.0761 | 4.16552 |
| stop_1.5atr|cost_x1 | 161 | 0.413754 | 70 | 0.781355 | 3.1672 | 3.006077 |
| stop_2.0atr|cost_x1 | 160 | 0.318514 | 70 | 0.596041 | 3.0226 | 2.858662 |
| flip_6|cost_x1 | 162 | 0.403657 | 70 | 0.78524 | 3.2017 | 3.006077 |
| tp_1R_stop_1.5atr|cost_x1 | 163 | 0.186193 | 70 | 0.194588 | 1.6085 | 3.879542 |
| tp_2R_stop_1.5atr|cost_x1 | 163 | 0.339924 | 70 | 0.371364 | 2.03 | 3.006077 |
| be_after_1R_stop_1.5atr|cost_x1 | 163 | 0.061918 | 70 | 0.016174 | 1.0479 | 5.809552 |
| time_6|cost_x1.5 | 159 | 0.41959 | 70 | 0.855441 | 3.6473 | 4.456168 |
| stop_1.0atr|cost_x1.5 | 162 | 0.565951 | 70 | 0.941185 | 2.9167 | 4.329227 |
| stop_1.5atr|cost_x1.5 | 161 | 0.378196 | 70 | 0.754527 | 3.0314 | 3.140726 |
| stop_2.0atr|cost_x1.5 | 160 | 0.29182 | 70 | 0.57592 | 2.9053 | 2.997786 |
| flip_6|cost_x1.5 | 162 | 0.368221 | 70 | 0.758411 | 3.0635 | 3.140726 |
| tp_1R_stop_1.5atr|cost_x1.5 | 163 | 0.150672 | 70 | 0.16776 | 1.5101 | 4.150072 |
| tp_2R_stop_1.5atr|cost_x1.5 | 163 | 0.304403 | 70 | 0.344535 | 1.9276 | 3.140726 |
| be_after_1R_stop_1.5atr|cost_x1.5 | 163 | 0.026397 | 70 | -0.010654 | 0.97 | 6.266754 |
| time_6|cost_x2 | 159 | 0.38388 | 70 | 0.828613 | 3.4967 | 4.549923 |
| stop_1.0atr|cost_x2 | 162 | 0.512797 | 70 | 0.900942 | 2.7687 | 4.591608 |
| stop_1.5atr|cost_x2 | 161 | 0.342638 | 70 | 0.727698 | 2.9034 | 3.275374 |
| stop_2.0atr|cost_x2 | 160 | 0.265126 | 70 | 0.555798 | 2.7938 | 3.200684 |
| flip_6|cost_x2 | 162 | 0.332785 | 70 | 0.731583 | 2.9332 | 3.275374 |
| tp_1R_stop_1.5atr|cost_x2 | 163 | 0.11515 | 70 | 0.140931 | 1.417 | 4.420602 |
| tp_2R_stop_1.5atr|cost_x2 | 163 | 0.268882 | 70 | 0.317707 | 1.831 | 3.275374 |
| be_after_1R_stop_1.5atr|cost_x2 | 163 | -0.009124 | 70 | -0.037483 | 0.8997 | 6.723957 |

IEX/SIP QQQ comparison is blocked because no retained IEX-only and SIP histories exist; no new provider/key/spend was used.

Evidence JSON: `t417_vwap_validation.json`.

