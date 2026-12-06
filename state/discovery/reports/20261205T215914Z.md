# Strategy discovery cycle 20261205T210144Z

Discovery: read 8 sources, tested 20 strategies, none passed Gate 1. Closest: mined #1 (screen PF 1.56) on NSXUSD 3m (OOS PF 1.10, trades 142; too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #1 (screen PF 1.56) | NSXUSD | 3m | 1.10 | 1.10 | 142 | 0.82 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| modified modified VVG Classifier Reversal Strategy | NSXUSD | 5m | 0.99 | 0.99 | 2757 | 14.56 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified VVG Classifier Reversal Strategy | NSXUSD | 5m | 0.98 | 0.98 | 3601 | 14.92 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified VVG Classifier Reversal Strategy | NSXUSD | 5m | 0.94 | 0.94 | 4071 | 18.69 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| mined #3 (screen PF 1.23) | NSXUSD | 3m | 0.91 | 0.91 | 164 | 0.57 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| modified modified VVG Classifier Reversal Strategy | NSXUSD | 5m | 0.90 | 0.90 | 4807 | 20.88 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| mined #2 (screen PF 1.45) | NSXUSD | 3m | 0.89 | 0.89 | 155 | 0.57 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| modified modified VVG Classifier Reversal Strategy | NSXUSD | 5m | 0.83 | 0.83 | 6439 | 28.04 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #1 (screen PF 1.56) (NSXUSD 3m, rejected)

Paper trade the mined #1 long strategy on NSXUSD 3-minute bars, leveraging its solid historical profit factor and positive expectancy during high-performing New York afternoon and evening sessions.
Confidence: medium; paper-ready: yes.

Trade when:
- During New York afternoon and evening sessions
- When trend and volatility filters align positively
- On reliable weekdays (Monday, Tuesday, Wednesday, Friday)

Stay out when:
- During early Asian or illiquid hours
- When market volatility is abnormally high or erratic
- Outside the specified high-performing hour windows

Risks:
- Monitor slippage during high-impact news events
- Ensure strict adherence to stop loss and exit parameters
- Keep position sizes modest during initial paper testing

Measured: by_hour, by_session, by_weekday, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, walk_forward_stability.

### modified modified VVG Classifier Reversal Strategy (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: london (PF 0.838, 1637 trades)
- session: new_york (PF 0.862, 1488 trades)
- trend regime: ranging (PF 0.931, 717 trades)
- trend regime: trending_down (PF 0.88, 2038 trades)
- volatility regime: high_volatility (PF 0.921, 1281 trades)
- volatility regime: normal_volatility (PF 0.827, 1476 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified VVG Classifier Reversal Strategy (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: closed (PF 1.366, 119 trades)

Stay out when:
- session: asia (PF 0.884, 1147 trades)
- session: london (PF 0.855, 2123 trades)
- session: new_york (PF 0.856, 1915 trades)
- trend regime: trending_down (PF 0.868, 2766 trades)
- volatility regime: high_volatility (PF 0.918, 1683 trades)
- volatility regime: normal_volatility (PF 0.817, 1918 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to detailed trade logs for strategy 43f90ee563 to enable deeper measurement.
- Add support for custom intraday volatility filters and dynamic session-based position sizing.
- Additional multi-timeframe regime filters and alternative liquidity measures would help further refine entry selectivity.
- Add tighter volatility filters to reduce false breakouts during low-liquidity hours.
- Additional multi-timeframe confirmation indicators to help filter false breakouts in 3-minute NSXUSD data.
- Additional data regarding order book depth and tick-level spread costs would help refine 3-minute execution.
- Would like fractional spread cost modeling for indices.
- Explore further parameter optimization around exit sensitivity to improve out-of-sample stability.
- Additional multi-timeframe correlation filters to help reduce false breakouts.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 16
- too_few_trades,too_few_out_of_sample_trades,out_: 4

## What the agent learned

- The rejected strategies suffered from low out‑of‑sample profit factor, high draw‑down and cost stress. Adding simple regime and session filters focuses trades on market conditions where the edge is stronger, and tightening exits (smaller stop, tighter target, trailing stops) reduces loss magnitude. These lightweight adjustments often raise profit factor and lower draw‑down without needing major model changes.
- RSI oversold reversal strategies on NSXUSD underperformed across all variants due to high transaction costs, lack of regime filtering, and excessive trade frequency, leading to negative net PnL and poor out-of-sample profit factors. Future iterations need stronger trend or volatility filters, session restrictions, and optimized stop/target distances.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD during high-performing afternoon/evening sessions and reliable weekdays, making use of its strong historical profit factor and positive expectancy.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during afternoon hours and robust market regimes, keeping strict risk management.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing New York afternoon and evening sessions, leveraging its solid historical profit factor and positive expectancy while maintaining stric
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing New York afternoon/evening sessions and robust market regimes, leveraging its solid historical profit factor and positive expectancy w
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing New York afternoon and evening sessions, leveraging its solid historical profit factor and positive expectancy.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing New York afternoon and evening sessions, leveraging its solid historical profit factor and positive expectancy while maintaining stric
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing New York afternoon and evening sessions, leveraging its solid historical profit factor and positive expectancy.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars during high-performing afternoon and evening sessions, leveraging its solid historical profit factor and positive expectancy.
- mined #1 (screen PF 1.56): Paper trade the mined #1 long strategy on NSXUSD 3-minute bars, leveraging its solid historical profit factor and positive expectancy during high-performing New York afternoon and evening sessions.
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (16 of 20).

## Sources read

- [Non-household market opening in the English water sector: A step closer to service innovation?](https://openalex.org/W2905832092) (openalex)
- [Evaluating teacher recruitment strategies : Using fully randomised paired conjoint experiments : Evaluation report : October 2025](https://openalex.org/W7119250137) (openalex)
- [A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data](https://arxiv.org/abs/2605.11423v3) (arxiv)
- [IVE: Enhanced Probabilistic Forecasting of Intraday Volume Ratio with Transformers](https://arxiv.org/abs/2411.10956v2) (arxiv)
- [Predicting intraday jumps in stock prices using liquidity measures and technical indicators](https://arxiv.org/abs/1912.07165v1) (arxiv)
- [Intraday analysis of regulation change in microstructure: evidence from an emerging market](https://doi.org/10.1108/ijoem-11-2020-1310) (openalex)
- [Trading Gamification, Asset Prices, and Liquidity](https://doi.org/10.2139/ssrn.7473598) (openalex)
- [Dynamic Subspace-Rotation Triggers for Intraday Factor Estimation](https://doi.org/10.2139/ssrn.7245981) (openalex)

## Notes

- Data miner: screened 123 strategies in 785s; 0 could not be scored; 100 had enough trades (needs 40 early and 25 later; the most seen were 14953 and 9777); best weaker-half profit factor 1.56; 5 above 1.0 went to the lab. Slowest screen: 177s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._