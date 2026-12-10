# Strategy discovery cycle 20261209T234920Z

Discovery: read 2 sources, tested 6 strategies, none passed Gate 1. Closest: mined #4 (screen PF 1.18) on NSXUSD 5m (OOS PF 1.06, trades 168; too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed).

> The language model was unavailable (budget or provider); only deterministic modifications of earlier near-misses were tried.

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #4 (screen PF 1.18) | NSXUSD | 5m | 1.06 | 1.06 | 168 | 0.81 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #1 (screen PF 1.38) | NSXUSD | 5m | 1.03 | 1.03 | 168 | 0.61 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #2 (screen PF 1.22) | NSXUSD | 5m | 0.91 | 0.91 | 168 | 0.85 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #3 (screen PF 1.21) | NSXUSD | 5m | 0.86 | 0.86 | 168 | 0.67 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #5 (screen PF 1.16) | NSXUSD | 5m | 0.77 | 0.77 | 168 | 1.02 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #6 (screen PF 1.03) | NSXUSD | 5m | 0.71 | 0.71 | 168 | 0.73 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |

## Studies and how to trade them (paper only)

### mined #1 (screen PF 1.38) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: exit_reasons, overview, parameter_sensitivity, walk_forward_stability.

### mined #4 (screen PF 1.18) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.172, 167 trades)
- session: new_york (PF 1.234, 101 trades)
- trend regime: trending_down (PF 1.183, 168 trades)
- volatility regime: high_volatility (PF 1.237, 66 trades)

Stay out when:
- session: asia (PF 0.664, 33 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #2 (screen PF 1.22) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.308, 167 trades)
- session: new_york (PF 1.253, 101 trades)
- trend regime: trending_down (PF 1.322, 168 trades)
- volatility regime: high_volatility (PF 1.393, 66 trades)
- volatility regime: normal_volatility (PF 1.221, 102 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Explore alternative indicator combinations for NSXUSD to improve out-of-sample robustness.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 6

## What the agent learned

- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (6 of 6).

## Sources read

- [JFAA: Technical Report for the EPIC-KITCHENS-100 Action Anticipation Challenge at EgoVis 2026](https://arxiv.org/abs/2605.20904v1) (arxiv)
- [SAIC_Cambridge-HuPBA-FBK Submission to the EPIC-Kitchens-100 Action Recognition Challenge 2021](https://arxiv.org/abs/2110.02902v1) (arxiv)

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- The model returned unusable output for discovery_researcher.
- The model returned unusable output for discovery_analyst.
- Data miner: screened 139 strategies in 620s; 0 could not be scored; 109 had enough trades (needs 40 early and 25 later; the most seen were 11449 and 8516); best weaker-half profit factor 1.38; 6 above 1.0 went to the lab. Slowest screen: 179s (XAUUSD 3m).
- The language model is unavailable (ModelUnavailable: model and configured fallback failed safely: model endpoint returned HTTP 400).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._