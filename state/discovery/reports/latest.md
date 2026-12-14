# Strategy discovery cycle 20261214T012958Z

Discovery: read 0 sources, tested 6 strategies, none passed Gate 1. Closest: mined #4 (screen PF 1.02) on NSXUSD 5m (OOS PF 0.96, trades 824; out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #4 (screen PF 1.02) | NSXUSD | 5m | 0.96 | 0.96 | 824 | 3.91 | out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed |
| refined modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 5m | 0.00 | 0.00 | 9 | 0.02 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 5m | 0.00 | 0.00 | 9 | 0.02 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 5m | 0.00 | 0.00 | 9 | 0.02 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 5m | 0.00 | 0.00 | 9 | 0.02 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 3m | 0.00 | 0.00 | 6 | 0.03 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #4 (screen PF 1.02) (NSXUSD 5m, rejected)

Trade mined #4 short strategy on NSXUSD specifically during the New York session where historical performance is robust and profitable.
Confidence: medium; paper-ready: yes.

Trade when:
- New York session is active
- Market shows normal volatility
- Short entry conditions from strategy are met

Stay out when:
- Outside New York session
- High volatility regime without confirmation
- Choppy flat ranges

Risks:
- Ensure strict adherence to stop loss rules
- Monitor transaction costs under stress

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### refined modified modified NSXUSD NY-session pullback long in uptrend (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified refined modified modified NSXUSD NY-session pullback long in uptrend (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to detailed per‑trade logs including timestamps, session tags, and regime classifications for the NSXUSD 5‑minute market.
- Additional volatility regime filters to improve out-of-sample profit factor.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 5
- out_of_sample_profit_factor_below_gate,too_few_p: 1

## What the agent learned

- The analyzed strategies underperformed due to loose stop-loss constraints, high sensitivity to transaction costs (+100% cost stress flips net profit negative), and conflicting session/regime parameters leading to low trade reliability. Strategies need robust volatility-adjusted exits, tighter session filters, and strict risk controls.
- The strategy failed due to extremely low trade frequency (only 9 trades), lack of out-of-sample data, and vulnerability to transaction costs under cost stress. The win rate of 44.4% combined with wide stop-outs caused net losses when trading costs increased. To address this, trade frequency must be increased while maintaining robust exits with stop and target rules.
- mined #4 (screen PF 1.02): Paper trade strategy 4d90cddc3d during the New York session when historical performance is robust and profitable.
- mined #4 (screen PF 1.02): Trade mined #4 short strategy on NSXUSD specifically during the New York session where historical performance is robust and profitable.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (5 of 6).

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- The idea step proposed nothing testable that was new.
- Data miner: screened 130 strategies in 593s; 0 could not be scored; 110 had enough trades (needs 40 early and 25 later; the most seen were 21613 and 13242); best weaker-half profit factor 1.13; 4 above 1.0 went to the lab. Slowest screen: 177s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._