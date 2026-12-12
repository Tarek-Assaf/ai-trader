# Strategy discovery cycle 20261212T011944Z

Discovery: read 1 sources, tested 17 strategies, none passed Gate 1. Closest: mined #2 (screen PF 1.29) on NSXUSD 5m (OOS PF 1.55, trades 242; too_few_trades,too_few_out_of_sample_trades,adjusted_significance_failed).

> The language model was unavailable (budget or provider); only deterministic modifications of earlier near-misses were tried.

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #2 (screen PF 1.29) | NSXUSD | 5m | 1.55 | 1.55 | 242 | 5.16 | too_few_trades,too_few_out_of_sample_trades,adjusted_significance_failed |
| mined #6 (screen PF 1.22) | NSXUSD | 5m | 1.29 | 1.29 | 513 | 3.02 | out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| modified modified XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.74 | 0.74 | 2598 | 4.49 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.69 | 0.69 | 5026 | 8.44 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.68 | 0.68 | 3256 | 5.41 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.65 | 0.65 | 6469 | 10.68 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.64 | 0.64 | 6683 | 10.79 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| XAUUSD 5‑minute short RSI overbought in Asia | XAUUSD | 5m | 0.62 | 0.62 | 6840 | 10.96 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #2 (screen PF 1.29) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.225, 117 trades)
- session: new_york (PF 1.356, 238 trades)
- trend regime: trending_up (PF 1.359, 242 trades)
- volatility regime: high_volatility (PF 1.398, 173 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #6 (screen PF 1.22) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.375, 266 trades)
- session: new_york (PF 1.328, 506 trades)
- trend regime: trending_up (PF 1.295, 513 trades)
- volatility regime: high_volatility (PF 1.271, 354 trades)
- volatility regime: normal_volatility (PF 1.429, 159 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified XAUUSD 5‑minute short RSI overbought in Asia (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.284, 2582 trades)
- session: london (PF 0.294, 683 trades)
- trend regime: ranging (PF 0.216, 799 trades)
- trend regime: trending_up (PF 0.309, 1799 trades)
- volatility regime: high_volatility (PF 0.444, 337 trades)
- volatility regime: normal_volatility (PF 0.234, 2261 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 11
- too_few_trades,too_few_out_of_sample_trades,out_: 4
- too_few_trades,too_few_out_of_sample_trades,adju: 1
- out_of_sample_profit_factor_below_gate,adjusted_: 1

## What the agent learned

- The strategy suffered from high transaction costs eating into a low win rate, and poor out-of-sample performance across all sessions and years due to rigid overbought RSI short entries without trend filters.
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (11 of 17).

## Sources read

- [High Energy Astrophysics Research and Programmatic Support](https://openalex.org/W2144374670) (openalex)

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- The idea step proposed nothing testable that was new.
- The language model is unavailable (BudgetExceeded: configured LLM daily or monthly spend cap reached).
- Data miner: screened 113 strategies in 668s; 0 could not be scored; 89 had enough trades (needs 40 early and 25 later; the most seen were 19742 and 14157); best weaker-half profit factor 1.33; 6 above 1.0 went to the lab. Slowest screen: 176s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._