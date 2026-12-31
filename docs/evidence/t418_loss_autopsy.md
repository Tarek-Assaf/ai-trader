# T-418 VWAP loss autopsy

Research-only study on retained NSXUSD data. No broker calls, orders, alerts, or runtime control changes. Full trade-level rows: `t418_loss_trades.csv`. Valid JSON: `t418_loss_autopsy.json`.

## Results
### 15m
Baseline: {"max_drawdown_r":7.460089,"mean_r":0.511499,"net_r":119.17916,"profit_factor":2.4572,"trades":233,"win_rate":0.5536}
Train: {"max_drawdown_r":7.460089,"mean_r":0.395609,"net_r":64.484281,"profit_factor":2.1403,"trades":163,"win_rate":0.546}
Holdout: {"max_drawdown_r":3.006077,"mean_r":0.781355,"net_r":54.694879,"profit_factor":3.1672,"trades":70,"win_rate":0.5714}
Loss counts by cause: {"fast_reversal_at_entry":80,"late_session_drift":1,"other":13,"trend_day_against_short":10}
Multiple-testing variants: 21

| Filter/pause | Train PF | Train mean R | Holdout PF | Holdout mean R | Removed |
|---|---:|---:|---:|---:|---:|
| close_confirmation | 3.19 | 0.582217 | 3.7618 | 0.9091 | 29 |
| exclude_close_session | 2.1233 | 0.396529 | 3.057 | 0.74456 | 29 |
| exclude_late_hour | 2.0004 | 0.358743 | 2.6786 | 0.619109 | 46 |
| min_relvol_1 | 2.1403 | 0.395609 | 3.1672 | 0.781355 | 0 |
| min_relvol_1_5 | 2.1403 | 0.395609 | 3.1672 | 0.781355 | 0 |
| not_trend_day_against_short | 1.7576 | 0.246386 | 2.1886 | 0.474883 | 112 |
| pause_after_2_losses | 2.1966 | 0.411573 | 3.1672 | 0.781355 | 3 |
| pause_after_3_losses | 2.1556 | 0.40252 | 3.1672 | 0.781355 | 2 |
| pause_at_2R_drawdown | 2.1966 | 0.411573 | 3.1672 | 0.781355 | 3 |
| pause_at_3R_drawdown | 2.1556 | 0.40252 | 3.1672 | 0.781355 | 2 |
| retest_confirmation | 0.837 | -0.080991 | 1.9697 | 0.551019 | 176 |
| vix_lt_25 | 1.8103 | 0.31337 | 2.5799 | 0.606313 | 74 |

| Exit variant | Train PF | Train mean R | Holdout PF | Holdout mean R |
|---|---:|---:|---:|---:|
| be_after_1R_stop_1.5atr | 1.196 | 0.061918 | 1.0479 | 0.016174 |
| partial_1R_runner | 1.3983 | 0.117512 | 1.2737 | 0.08754 |
| stop_1.0atr | 2.2673 | 0.601156 | 3.0761 | 0.981428 |
| stop_1.5atr | 2.1403 | 0.395609 | 3.1672 | 0.781355 |
| stop_2.0atr | 2.121 | 0.302597 | 3.0226 | 0.596041 |
| time_6 | 2.1624 | 0.432837 | 3.8063 | 0.88227 |
| tp_1R_stop_1.5atr | 1.6176 | 0.186193 | 1.6085 | 0.194588 |
| tp_2R_stop_1.5atr | 2.0189 | 0.339924 | 2.03 | 0.371364 |
| trailing_after_1R | 1.9812 | 0.36829 | 3.5855 | 0.856406 |

The min-relative-volume filters were applied; they remove zero rows because the candidate signal itself requires the `ema9_vwap_cross_volume` event. Close confirmation is applied to the next entry bar close below VWAP; retest confirmation is applied separately.
Scheduled-release and news fields are null because no retained FRED release-calendar/news lake was available in the VM workspace.

### 5m
Baseline: {"max_drawdown_r":16.161828,"mean_r":0.228089,"net_r":98.306258,"profit_factor":1.5262,"trades":431,"win_rate":0.5081}
Train: {"max_drawdown_r":16.161828,"mean_r":0.159041,"net_r":45.32677,"profit_factor":1.3515,"trades":285,"win_rate":0.5088}
Holdout: {"max_drawdown_r":7.138791,"mean_r":0.362873,"net_r":52.979488,"profit_factor":1.916,"trades":146,"win_rate":0.5068}
Loss counts by cause: {"fast_reversal_at_entry":145,"late_session_drift":4,"other":24,"trend_day_against_short":39}
Multiple-testing variants: 21

| Filter/pause | Train PF | Train mean R | Holdout PF | Holdout mean R | Removed |
|---|---:|---:|---:|---:|---:|
| close_confirmation | 1.6451 | 0.262008 | 2.2268 | 0.443682 | 49 |
| exclude_close_session | 1.4177 | 0.184494 | 1.8943 | 0.35263 | 48 |
| exclude_late_hour | 1.2821 | 0.129446 | 2.0475 | 0.39048 | 81 |
| min_relvol_1 | 1.3515 | 0.159041 | 1.916 | 0.362873 | 0 |
| min_relvol_1_5 | 1.3515 | 0.159041 | 1.916 | 0.362873 | 0 |
| not_trend_day_against_short | 1.0958 | 0.042788 | 1.5201 | 0.189919 | 204 |
| pause_after_2_losses | 1.3208 | 0.147669 | 2.0449 | 0.402792 | 20 |
| pause_after_3_losses | 1.3299 | 0.151074 | 1.9872 | 0.384077 | 9 |
| pause_at_2R_drawdown | 1.3101 | 0.144536 | 2.0423 | 0.403371 | 40 |
| pause_at_3R_drawdown | 1.3614 | 0.1649 | 2.0111 | 0.391029 | 25 |
| retest_confirmation | 0.7742 | -0.132464 | 1.526 | 0.306141 | 340 |
| vix_lt_25 | 1.4391 | 0.186908 | 1.8794 | 0.356638 | 131 |

| Exit variant | Train PF | Train mean R | Holdout PF | Holdout mean R |
|---|---:|---:|---:|---:|
| be_after_1R_stop_1.5atr | 0.7964 | -0.087912 | 0.9369 | -0.023807 |
| partial_1R_runner | 0.9178 | -0.032369 | 1.1275 | 0.0427 |
| stop_1.0atr | 1.3123 | 0.19332 | 1.4575 | 0.277823 |
| stop_1.5atr | 1.3515 | 0.159041 | 1.916 | 0.362873 |
| stop_2.0atr | 1.296 | 0.108853 | 1.9344 | 0.282681 |
| time_6 | 1.2567 | 0.138332 | 1.8545 | 0.362639 |
| tp_1R_stop_1.5atr | 1.0345 | 0.01417 | 1.3683 | 0.123371 |
| tp_2R_stop_1.5atr | 1.2529 | 0.114434 | 1.8449 | 0.302621 |
| trailing_after_1R | 1.3348 | 0.153411 | 1.9757 | 0.37642 |

The min-relative-volume filters were applied; they remove zero rows because the candidate signal itself requires the `ema9_vwap_cross_volume` event. Close confirmation is applied to the next entry bar close below VWAP; retest confirmation is applied separately.
Scheduled-release and news fields are null because no retained FRED release-calendar/news lake was available in the VM workspace.


