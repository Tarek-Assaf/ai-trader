# Strategy discovery cycle 20261215T012044Z

Discovery: read 0 sources, tested 13 strategies, none passed Gate 1. Closest: filtered mined #5 (screen PF 1.00) on NSXUSD 5m (OOS PF 2.05, trades 128; too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| filtered mined #5 (screen PF 1.00) | NSXUSD | 5m | 2.05 | 2.05 | 128 | 1.66 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,adjusted_significance_failed |
| filtered mined #1 (screen PF 1.19) | NSXUSD | 5m | 1.29 | 1.29 | 392 | 2.38 | out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| mined #5 (screen PF 1.00) | NSXUSD | 5m | 1.28 | 1.28 | 1049 | 2.35 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 5m | 1.19 | 1.19 | 130 | 1.00 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| filtered mined #1 (screen PF 1.19) | NSXUSD | 5m | 1.19 | 1.19 | 444 | 1.90 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #1 (screen PF 1.19) | NSXUSD | 5m | 1.18 | 1.18 | 567 | 1.91 | out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| refined modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 5m | 1.17 | 1.17 | 132 | 0.95 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| modified refined modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 5m | 1.10 | 1.10 | 130 | 1.04 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |

## Studies and how to trade them (paper only)

### mined #5 (screen PF 1.00) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- volatility regime: high_volatility (PF 1.465, 107 trades)

Stay out when:
- session: london (PF 0.916, 342 trades)
- trend regime: trending_up (PF 0.945, 534 trades)
- volatility regime: normal_volatility (PF 0.903, 942 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

Modified and merged versions tested:

| Version | How | OOS PF | Holdout PF | Trades | Verdict |
|---|---|---|---|---|---|
| filtered mined #5 (screen PF 1.00) | study | 2.05 | 2.05 | 128 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,adjusted_significance_failed |

### modified refined modified modified NSXUSD NY-session pullback long in uptrend (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- volatility regime: normal_volatility (PF 1.597, 64 trades)

Stay out when:
- volatility regime: high_volatility (PF 0.877, 66 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #1 (screen PF 1.19) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.501, 378 trades)
- trend regime: ranging (PF 1.346, 213 trades)
- trend regime: trending_up (PF 1.392, 323 trades)
- volatility regime: high_volatility (PF 1.357, 284 trades)
- volatility regime: normal_volatility (PF 1.268, 283 trades)

Stay out when:
- session: asia (PF 0.894, 144 trades)
- session: closed (PF 0.719, 45 trades)
- trend regime: trending_down (PF 0.711, 31 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

Modified and merged versions tested:

| Version | How | OOS PF | Holdout PF | Trades | Verdict |
|---|---|---|---|---|---|
| filtered mined #1 (screen PF 1.19) | study | 1.29 | 1.29 | 392 | out_of_sample_profit_factor_below_gate,adjusted_significance_failed |
| filtered mined #1 (screen PF 1.19) | study | 1.19 | 1.19 | 444 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,adjusted_significance_fa |

## What the agent asked for

- Access to extended out‑of‑sample data covering the next 12 months and a cost‑impact simulation tool would help evaluate the strategy under realistic transaction costs.
- more granular NSXUSD 5‑minute tick data with commission breakdown

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 5
- out_of_sample_profit_factor_below_gate,adjusted_: 5
- out_of_sample_profit_factor_below_gate,walk_forw: 2
- too_few_trades,too_few_out_of_sample_trades,walk: 1

## What the agent learned

- The analyzed strategies suffered from low trade frequency, session-specific drawdowns (e.g., Asia session losses), and vulnerability to transaction costs under higher stress tests. Strategies with tight stop losses relative to targets or lack of adequate volatility/trend confirmation performed poorly or failed to secure reliable profit factors. Modifications should focus on robust trend filters, optimal session alignment, and balanced risk-reward structures.
- The strategy failed due to insufficient trade frequency, poor out-of-sample consistency, and wide stop-outs leading to a low profit factor in recent periods (especially 2025). The strict trend and session filters limited opportunities, while fixed ATR stops resulted in 100% loss on stopped trades.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (5 of 13).

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 0 measured as noise.
- The idea step proposed nothing testable that was new.
- Data miner: screened 140 strategies in 606s; 0 could not be scored; 114 had enough trades (needs 40 early and 25 later; the most seen were 10822 and 6336); best weaker-half profit factor 1.19; 5 above 1.0 went to the lab. Slowest screen: 178s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._