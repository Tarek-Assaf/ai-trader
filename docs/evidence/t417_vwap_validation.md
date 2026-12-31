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

Random controls use the same causal ATR risk denominator, cost scaling and exit rule as the signal rows. The JSON includes 100-repetition train and holdout distributions plus per-year control summaries for every variant.

- `time_6|cost_x1` controls: train mean R -0.115165; holdout mean R -0.103329; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.107865, 'min_rep_mean_r': -0.811706, 'max_rep_mean_r': 0.426054}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.095349, 'min_rep_mean_r': -0.79758, 'max_rep_mean_r': 0.514984}}.
- `stop_1.0atr|cost_x1` controls: train mean R -0.144798; holdout mean R -0.107009; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.111332, 'min_rep_mean_r': -0.680642, 'max_rep_mean_r': 0.837078}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.097618, 'min_rep_mean_r': -0.67561, 'max_rep_mean_r': 0.64832}}.
- `stop_1.5atr|cost_x1` controls: train mean R -0.103667; holdout mean R -0.072442; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.079696, 'min_rep_mean_r': -0.686274, 'max_rep_mean_r': 0.514551}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.062644, 'min_rep_mean_r': -0.531047, 'max_rep_mean_r': 0.423906}}.
- `stop_2.0atr|cost_x1` controls: train mean R -0.077405; holdout mean R -0.060588; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.055218, 'min_rep_mean_r': -0.513572, 'max_rep_mean_r': 0.382193}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.063361, 'min_rep_mean_r': -0.468395, 'max_rep_mean_r': 0.332772}}.
- `flip_6|cost_x1` controls: train mean R -0.104533; holdout mean R -0.074654; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.082283, 'min_rep_mean_r': -0.686274, 'max_rep_mean_r': 0.514551}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.064387, 'min_rep_mean_r': -0.531047, 'max_rep_mean_r': 0.423906}}.
- `tp_1R_stop_1.5atr|cost_x1` controls: train mean R -0.132388; holdout mean R -0.078215; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.100533, 'min_rep_mean_r': -0.547584, 'max_rep_mean_r': 0.21187}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.054931, 'min_rep_mean_r': -0.474374, 'max_rep_mean_r': 0.300641}}.
- `tp_2R_stop_1.5atr|cost_x1` controls: train mean R -0.113804; holdout mean R -0.077794; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.093453, 'min_rep_mean_r': -0.616549, 'max_rep_mean_r': 0.42702}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.060907, 'min_rep_mean_r': -0.488329, 'max_rep_mean_r': 0.395737}}.
- `be_after_1R_stop_1.5atr|cost_x1` controls: train mean R -0.227104; holdout mean R -0.20876; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.226155, 'min_rep_mean_r': -0.610542, 'max_rep_mean_r': 0.157033}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.192341, 'min_rep_mean_r': -0.574475, 'max_rep_mean_r': 0.171032}}.
- `time_6|cost_x1.5` controls: train mean R -0.162105; holdout mean R -0.139933; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.148559, 'min_rep_mean_r': -0.856697, 'max_rep_mean_r': 0.389902}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.127834, 'min_rep_mean_r': -0.827986, 'max_rep_mean_r': 0.480695}}.
- `stop_1.0atr|cost_x1.5` controls: train mean R -0.215224; holdout mean R -0.161906; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.172358, 'min_rep_mean_r': -0.738743, 'max_rep_mean_r': 0.768396}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.146343, 'min_rep_mean_r': -0.733655, 'max_rep_mean_r': 0.599515}}.
- `stop_1.5atr|cost_x1.5` controls: train mean R -0.150628; holdout mean R -0.109034; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.120378, 'min_rep_mean_r': -0.725008, 'max_rep_mean_r': 0.477409}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.095114, 'min_rep_mean_r': -0.569743, 'max_rep_mean_r': 0.389617}}.
- `stop_2.0atr|cost_x1.5` controls: train mean R -0.112604; holdout mean R -0.088035; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.085732, 'min_rep_mean_r': -0.542622, 'max_rep_mean_r': 0.354336}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.087718, 'min_rep_mean_r': -0.497417, 'max_rep_mean_r': 0.30837}}.
- `flip_6|cost_x1.5` controls: train mean R -0.151483; holdout mean R -0.111245; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.122965, 'min_rep_mean_r': -0.725008, 'max_rep_mean_r': 0.477409}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.096857, 'min_rep_mean_r': -0.569743, 'max_rep_mean_r': 0.389617}}.
- `tp_1R_stop_1.5atr|cost_x1.5` controls: train mean R -0.179345; holdout mean R -0.114821; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.141278, 'min_rep_mean_r': -0.586318, 'max_rep_mean_r': 0.175718}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.087382, 'min_rep_mean_r': -0.50542, 'max_rep_mean_r': 0.270719}}.
- `tp_2R_stop_1.5atr|cost_x1.5` controls: train mean R -0.160769; holdout mean R -0.114392; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.134176, 'min_rep_mean_r': -0.655283, 'max_rep_mean_r': 0.390868}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.093362, 'min_rep_mean_r': -0.522817, 'max_rep_mean_r': 0.364337}}.
- `be_after_1R_stop_1.5atr|cost_x1.5` controls: train mean R -0.274074; holdout mean R -0.245362; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.266867, 'min_rep_mean_r': -0.656599, 'max_rep_mean_r': 0.118173}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.224807, 'min_rep_mean_r': -0.611187, 'max_rep_mean_r': 0.136839}}.
- `time_6|cost_x2` controls: train mean R -0.209045; holdout mean R -0.176536; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.189254, 'min_rep_mean_r': -0.901689, 'max_rep_mean_r': 0.353751}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.160319, 'min_rep_mean_r': -0.858392, 'max_rep_mean_r': 0.446405}}.
- `stop_1.0atr|cost_x2` controls: train mean R -0.285649; holdout mean R -0.216803; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.233384, 'min_rep_mean_r': -0.796844, 'max_rep_mean_r': 0.699715}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.195069, 'min_rep_mean_r': -0.7917, 'max_rep_mean_r': 0.55071}}.
- `stop_1.5atr|cost_x2` controls: train mean R -0.19759; holdout mean R -0.145625; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.16106, 'min_rep_mean_r': -0.763742, 'max_rep_mean_r': 0.440266}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.127585, 'min_rep_mean_r': -0.60844, 'max_rep_mean_r': 0.355327}}.
- `stop_2.0atr|cost_x2` controls: train mean R -0.147803; holdout mean R -0.115483; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.116246, 'min_rep_mean_r': -0.571673, 'max_rep_mean_r': 0.326479}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.112075, 'min_rep_mean_r': -0.52644, 'max_rep_mean_r': 0.283967}}.
- `flip_6|cost_x2` controls: train mean R -0.198432; holdout mean R -0.147837; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.163647, 'min_rep_mean_r': -0.763742, 'max_rep_mean_r': 0.440266}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.129328, 'min_rep_mean_r': -0.60844, 'max_rep_mean_r': 0.355327}}.
- `tp_1R_stop_1.5atr|cost_x2` controls: train mean R -0.226302; holdout mean R -0.151426; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.182023, 'min_rep_mean_r': -0.625052, 'max_rep_mean_r': 0.139567}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.119832, 'min_rep_mean_r': -0.536465, 'max_rep_mean_r': 0.240798}}.
- `tp_2R_stop_1.5atr|cost_x2` controls: train mean R -0.207734; holdout mean R -0.150989; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.174899, 'min_rep_mean_r': -0.694017, 'max_rep_mean_r': 0.354716}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.125816, 'min_rep_mean_r': -0.557306, 'max_rep_mean_r': 0.332936}}.
- `be_after_1R_stop_1.5atr|cost_x2` controls: train mean R -0.321044; holdout mean R -0.281964; holdout per-year {'2024': {'repetitions': 100, 'mean_of_rep_means_r': -0.307579, 'min_rep_mean_r': -0.702657, 'max_rep_mean_r': 0.079313}, '2025': {'repetitions': 100, 'mean_of_rep_means_r': -0.257273, 'min_rep_mean_r': -0.647899, 'max_rep_mean_r': 0.102647}}.

IEX/SIP QQQ comparison is blocked because no retained IEX-only and SIP histories exist; no new provider/key/spend was used.

Evidence JSON: `t417_vwap_validation.json`.
