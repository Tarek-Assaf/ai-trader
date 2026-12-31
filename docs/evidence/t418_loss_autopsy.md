# T-418 VWAP loss autopsy

Research-only study on retained NSXUSD data. No broker calls, orders, alerts, or runtime control changes.

## Summary
### 15m
Baseline: {'trades': 233, 'win_rate': 0.5536, 'mean_r': 0.511499, 'profit_factor': 2.4572, 'max_drawdown_r': 7.460089, 'net_r': 119.17916}
Train: {'trades': 163, 'win_rate': 0.546, 'mean_r': 0.395609, 'profit_factor': 2.1403, 'max_drawdown_r': 7.460089, 'net_r': 64.484281}
Holdout: {'trades': 70, 'win_rate': 0.5714, 'mean_r': 0.781355, 'profit_factor': 3.1672, 'max_drawdown_r': 3.006077, 'net_r': 54.694879}
Loss causes: {'fast_reversal_at_entry': 80, 'other': 13, 'trend_day_against_short': 10, 'late_session_drift': 1}

| Filter/pause | Train PF | Train mean R | Holdout PF | Holdout mean R | Removed |
|---|---:|---:|---:|---:|---:|
| exclude_close_session | 2.1233 | 0.396529 | 3.057 | 0.74456 | 29 |
| exclude_late_hour | 2.0004 | 0.358743 | 2.6786 | 0.619109 | 46 |
| min_relvol_1 | 2.1403 | 0.395609 | 3.1672 | 0.781355 | 0 |
| min_relvol_1_5 | 2.1403 | 0.395609 | 3.1672 | 0.781355 | 0 |
| not_trend_day_against_short | 1.7576 | 0.246386 | 2.1886 | 0.474883 | 112 |
| vix_lt_25 | 1.8103 | 0.31337 | 2.5799 | 0.606313 | 74 |
| close_confirmation | 2.1403 | 0.395609 | 3.1672 | 0.781355 | 0 |
| pause_after_2_losses | 2.1966 | 0.411573 | 3.1672 | 0.781355 | 3 |
| pause_after_3_losses | 2.1556 | 0.40252 | 3.1672 | 0.781355 | 2 |
| pause_at_2R_drawdown | 2.1966 | 0.411573 | 3.1672 | 0.781355 | 3 |
| pause_at_3R_drawdown | 2.1556 | 0.40252 | 3.1672 | 0.781355 | 2 |

Context buckets are included in the JSON with win rate, mean R, PF and drawdown. VIX values are joined where present; scheduled-release and news fields are null because no retained event/news lake was found.

### 5m
Baseline: {'trades': 431, 'win_rate': 0.5081, 'mean_r': 0.228089, 'profit_factor': 1.5262, 'max_drawdown_r': 16.161828, 'net_r': 98.306258}
Train: {'trades': 285, 'win_rate': 0.5088, 'mean_r': 0.159041, 'profit_factor': 1.3515, 'max_drawdown_r': 16.161828, 'net_r': 45.32677}
Holdout: {'trades': 146, 'win_rate': 0.5068, 'mean_r': 0.362873, 'profit_factor': 1.916, 'max_drawdown_r': 7.138791, 'net_r': 52.979488}
Loss causes: {'fast_reversal_at_entry': 145, 'trend_day_against_short': 39, 'late_session_drift': 4, 'other': 24}

| Filter/pause | Train PF | Train mean R | Holdout PF | Holdout mean R | Removed |
|---|---:|---:|---:|---:|---:|
| exclude_close_session | 1.4177 | 0.184494 | 1.8943 | 0.35263 | 48 |
| exclude_late_hour | 1.2821 | 0.129446 | 2.0475 | 0.39048 | 81 |
| min_relvol_1 | 1.3515 | 0.159041 | 1.916 | 0.362873 | 0 |
| min_relvol_1_5 | 1.3515 | 0.159041 | 1.916 | 0.362873 | 0 |
| not_trend_day_against_short | 1.0958 | 0.042788 | 1.5201 | 0.189919 | 204 |
| vix_lt_25 | 1.4391 | 0.186908 | 1.8794 | 0.356638 | 131 |
| close_confirmation | 1.3515 | 0.159041 | 1.916 | 0.362873 | 0 |
| pause_after_2_losses | 1.3208 | 0.147669 | 2.0449 | 0.402792 | 20 |
| pause_after_3_losses | 1.3299 | 0.151074 | 1.9872 | 0.384077 | 9 |
| pause_at_2R_drawdown | 1.3101 | 0.144536 | 2.0423 | 0.403371 | 40 |
| pause_at_3R_drawdown | 1.3614 | 0.1649 | 2.0111 | 0.391029 | 25 |

Context buckets are included in the JSON with win rate, mean R, PF and drawdown. VIX values are joined where present; scheduled-release and news fields are null because no retained event/news lake was found.



> Reviewer note (Claude, 31 Dec): the trade-level JSON referenced above was corrupt and is removed. `min_relvol_*` and `close_confirmation` removed 0 trades, so they were probably not applied. Republish a valid trade-level file (CSV or JSON) and fix those variants.
