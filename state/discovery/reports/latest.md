# Strategy discovery cycle 20261215T221451Z

Discovery: read 5 sources, tested 24 strategies, none passed Gate 1. Closest: mined #4 (screen PF 1.40) on NSXUSD 5m (OOS PF 3.65, trades 96; too_few_trades,too_few_out_of_sample_trades,too_few_profitable_regimes,adjusted_significance_failed).

> The language model was unavailable (budget or provider); only deterministic modifications of earlier near-misses were tried.

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #4 (screen PF 1.40) | NSXUSD | 5m | 3.65 | 3.65 | 96 | 0.34 | too_few_trades,too_few_out_of_sample_trades,too_few_profitable_regimes,adjusted_significance_failed |
| filtered mined #1 (screen PF 1.54) | NSXUSD | 5m | 1.83 | 1.83 | 89 | 0.52 | too_few_trades,too_few_out_of_sample_trades,too_few_profitable_regimes,adjusted_significance_failed |
| mined #1 (screen PF 1.54) | NSXUSD | 5m | 1.40 | 1.40 | 104 | 0.52 | too_few_trades,too_few_out_of_sample_trades,adjusted_significance_failed |
| mined #5 (screen PF 1.39) | NSXUSD | 5m | 1.31 | 1.31 | 93 | 0.50 | too_few_trades,too_few_out_of_sample_trades,too_few_profitable_regimes,adjusted_significance_failed |
| mined #6 (screen PF 1.36) | NSXUSD | 3m | 1.29 | 1.29 | 178 | 0.49 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| mined #2 (screen PF 1.47) | NSXUSD | 5m | 1.17 | 1.17 | 105 | 0.50 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| mined #3 (screen PF 1.40) | NSXUSD | 3m | 1.17 | 1.17 | 179 | 0.53 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| modified modified RSI‑overbought short for XAUUSD | XAUUSD | 3m | 0.67 | 0.67 | 7651 | 12.56 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #4 (screen PF 1.40) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.578, 86 trades)
- trend regime: ranging (PF 2.664, 47 trades)
- trend regime: trending_up (PF 1.243, 37 trades)
- volatility regime: high_volatility (PF 1.601, 96 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #1 (screen PF 1.54) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.877, 81 trades)
- trend regime: ranging (PF 2.445, 47 trades)
- trend regime: trending_up (PF 1.28, 42 trades)
- volatility regime: high_volatility (PF 1.753, 104 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

Modified and merged versions tested:

| Version | How | OOS PF | Holdout PF | Trades | Verdict |
|---|---|---|---|---|---|
| filtered mined #1 (screen PF 1.54) | study | 1.83 | 1.83 | 89 | too_few_trades,too_few_out_of_sample_trades,too_few_profitable_regimes,adjusted_significance_failed |

### mined #5 (screen PF 1.39) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.51, 83 trades)
- trend regime: ranging (PF 1.769, 45 trades)
- trend regime: trending_up (PF 1.193, 37 trades)
- volatility regime: high_volatility (PF 1.521, 93 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 17
- too_few_trades,too_few_out_of_sample_trades,out_: 3
- too_few_trades,too_few_out_of_sample_trades,too_: 3
- too_few_trades,too_few_out_of_sample_trades,adju: 1

## What the agent learned

- Both strategies were rejected because they showed very low profit factors, large drawdowns and negative net P&L across all sessions and years. Cost‑stress tests turned profit negative and no regime was profitable, indicating the exit stops were too tight and the trades were entered in unfavorable market regimes. Adding regime and session filters to focus on periods where the signal historically performed better, and widening stop distances while keeping a target, should improve profitability.
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (17 of 24).

## Sources read

- [The Price of Stability for First Price Auction](https://arxiv.org/abs/2207.04455v1) (arxiv)
- [Journal of Research of the U. S. Geological Survey, 1975, volume 3, issue 1](https://doi.org/10.3133/70007406) (openalex)
- [Reliability of Technical Stock Price Pattern Predictability](https://doi.org/10.3905/joi.2025.1.364) (openalex)
- [Probabilistic motional averaging](https://arxiv.org/abs/1912.04557v1) (arxiv)
- [Intraday correlation dynamics in Borsa Istanbul using score-driven Kalman Filtering](https://openalex.org/W7240333001) (openalex)

## Notes

- Market study (2026-12-15T20:47:00.971552+00:00): 0 reactions beat random bars, 709 measured as noise.
- The idea step proposed nothing testable that was new.
- The language model is unavailable (BudgetExceeded: configured LLM daily or monthly spend cap reached).
- Data miner: screened 144 strategies in 691s; 0 could not be scored; 105 had enough trades (needs 40 early and 25 later; the most seen were 13396 and 9257); best weaker-half profit factor 1.54; 6 above 1.0 went to the lab. Slowest screen: 154s (NSXUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._