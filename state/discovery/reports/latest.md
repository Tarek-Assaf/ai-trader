# Strategy discovery cycle 20261211T011447Z

Discovery: read 9 sources, tested 4 strategies, none passed Gate 1. Closest: mined #2 (screen PF 1.07) on NSXUSD 5m (OOS PF 0.88, trades 1012; out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed).

> The language model was unavailable (budget or provider); only deterministic modifications of earlier near-misses were tried.

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #2 (screen PF 1.07) | NSXUSD | 5m | 0.88 | 0.88 | 1012 | 2.67 | out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| mined #5 (screen PF 1.02) | NSXUSD | 5m | 0.86 | 0.86 | 918 | 4.51 | out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| mined #3 (screen PF 1.06) | NSXUSD | 5m | 0.82 | 0.82 | 300 | 1.26 | too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| mined #4 (screen PF 1.03) | NSXUSD | 5m | 0.79 | 0.79 | 329 | 1.24 | too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,adjusted_significance_failed |

## Studies and how to trade them (paper only)

### mined #2 (screen PF 1.07) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- volatility regime: normal_volatility (PF 0.773, 194 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #5 (screen PF 1.02) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- volatility regime: normal_volatility (PF 0.793, 169 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #3 (screen PF 1.06) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.534, 91 trades)
- volatility regime: high_volatility (PF 1.157, 229 trades)

Stay out when:
- volatility regime: normal_volatility (PF 0.932, 71 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,neighbor_: 2
- too_few_out_of_sample_trades,out_of_sample_profi: 2

## What the agent learned

- Most rejections this cycle: out_of_sample_profit_factor_below_gate,neighbor_ (2 of 4).

## Sources read

- [Macro-Modelling, Default and Money](https://doi.org/10.2139/ssrn.2788772) (openalex)
- [Average Cost Optimality Inequality for Markov Decision Processes with Borel Spaces and Universally Measurable Policies](https://arxiv.org/abs/2001.01357v3) (arxiv)
- [Hybrid Vector Auto Regression and Neural Network Model for Order Flow Imbalance Prediction in High Frequency Trading](https://arxiv.org/abs/2411.08382v1) (arxiv)
- [Is High-Frequency Trading a Threat to Financial Stability?](https://doi.org/10.18745/th.18841) (openalex)
- [High-Frequency Trading and Retail Investors: A Review of Manipulation Research and a Detection Model](https://doi.org/10.5281/zenodo.23669015) (openalex)
- [Gold, Oil, and Stocks](https://doi.org/10.48550/arxiv.1308.0210) (openalex)
- [Fields of Gold](https://doi.org/10.1515/9781501750106) (openalex)
- [Young Children's Construction of Physical Knowledge on Swings in the Outdoor Play Environment](https://openalex.org/W1511056437) (openalex)
- [Fields of Gold](https://openalex.org/W7137387194) (openalex)

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- The idea step proposed nothing testable that was new.
- The language model is unavailable (BudgetExceeded: configured LLM daily or monthly spend cap reached).
- Data miner: screened 138 strategies in 621s; 0 could not be scored; 116 had enough trades (needs 40 early and 25 later; the most seen were 14449 and 10466); best weaker-half profit factor 1.12; 6 above 1.0 went to the lab. Slowest screen: 175s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._