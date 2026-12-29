# Strategy discovery cycle 20261229T082937Z

Discovery: read 4 sources, tested 13 strategies, none passed Gate 1. Closest: Equity Momentum Volatility Surge Downside Follow-Through on NSXUSD 3m (OOS PF 0.79, trades 4566; out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed).

> The language model was unavailable (budget or provider); only deterministic modifications of earlier near-misses were tried.

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| Equity Momentum Volatility Surge Downside Follow-Through | NSXUSD | 3m | 0.79 | 0.79 | 4566 | 16.78 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| refined modified modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 5m | 0.77 | 0.77 | 1356 | 5.92 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| refined modified modified modified NSXUSD NY-session pullback long in uptrend | XAUUSD | 5m | 0.75 | 0.75 | 870 | 1.47 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 3m | 0.00 | 0.00 | 5 | 0.05 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| modified modified modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 3m | 0.00 | 0.00 | 5 | 0.07 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| modified modified modified modified NSXUSD NY-session pullback long in uptrend | NSXUSD | 3m | 0.00 | 0.00 | 5 | 0.05 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |

## Studies and how to trade them (paper only)

### refined modified modified modified NSXUSD NY-session pullback long in uptrend (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.759, 353 trades)
- session: london (PF 0.833, 1347 trades)
- session: new_york (PF 0.911, 753 trades)
- trend regime: trending_up (PF 0.829, 1356 trades)
- volatility regime: high_volatility (PF 0.907, 403 trades)
- volatility regime: normal_volatility (PF 0.753, 953 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### Equity Momentum Volatility Surge Downside Follow-Through (NSXUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.56, 1099 trades)
- session: london (PF 0.778, 1240 trades)
- session: new_york (PF 0.824, 3247 trades)
- trend regime: trending_down (PF 0.817, 3836 trades)
- trend regime: trending_up (PF 0.679, 730 trades)
- volatility regime: high_volatility (PF 0.843, 3239 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_session, by_trend_regime, by_volatility_regime, cost_stress, exit_reasons, holding_time, monte_carlo, overview.

### refined modified modified modified NSXUSD NY-session pullback long in uptrend (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.397, 217 trades)
- session: london (PF 0.423, 863 trades)
- session: new_york (PF 0.472, 455 trades)
- trend regime: ranging (PF 0.421, 870 trades)
- volatility regime: high_volatility (PF 0.523, 300 trades)
- volatility regime: normal_volatility (PF 0.338, 570 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to high‑frequency tick data for NSXUSD and XAUUSD to validate entry timing and refine stop/target distances.
- Access to a curated dataset of intra‑day NY‑session price action with ATR calculations for NSXUSD.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 8
- out_of_sample_profit_factor_below_gate,walk_forw: 3
- too_few_trades,too_few_out_of_sample_trades,walk: 2

## What the agent learned

- The prior strategies underperformed due to loose stop distances and unfavorable session filters, particularly during volatile New York session periods where false breakouts triggered stops prematurely. Additionally, the lack of robust trend confirmation in ranging regimes led to consecutive losses. To improve performance, we tighten the stop-loss parameters, restrict operations to more stable sessions, and add stricter volatility and regime filters.
- The strategy failed with only 5 trades across multi-year testing due to over-filtering: requiring deep oversold RSI (< 40) simultaneously with price above EMA(50) inside the strict 'trending_up' regime during NY sessions occurs extremely rarely. To achieve statistical validity, we must replace the narrow regime filter with broader conditions, widen pullback thresholds, and explore session-aligned momentum and VWAP reversion.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (8 of 13).

## Sources read

- [Capital Asset Pricing Model with Size Factor and Normalizing by Volatility Index](https://arxiv.org/abs/2411.19444v8) (arxiv)
- [An Approach to Efficient Fitting of Univariate and Multivariate Stochastic Volatility Models](https://arxiv.org/abs/1907.08372v1) (arxiv)
- [Volatility Forecasts with Market Trends](https://arxiv.org/abs/2606.20145v2) (arxiv)
- [On the Square Speed of Sound in High-Energy Collisions: Range of Values and How to Understand It](https://arxiv.org/abs/2412.01467v3) (arxiv)

## Planner card

- Planned at: 2026-12-29T08:29:37.068760+00:00
- Provider: planner
- Next studies:
  - Gold 5 minute opening range breakout liquidity sweep quantitative study
  - Nasdaq 100 1 minute opening range breakout volume confirmation research
  - XAUUSD 5 minute London session trend continuation moving average model
  - US100 3 minute VWAP standard deviation channel pullback paper
  - Gold 1 minute order flow imbalance momentum breakout research
  - Nasdaq 100 5 minute session VWAP trend continuation quantitative paper
- Study date: 2026-12-29
- Study window: unavailable (The planner input did not retain a candle date range.)

## Notes

- Market study (2026-12-22T21:14:56.011863+00:00): 0 reactions beat random bars, 709 measured as noise.
- The idea step proposed nothing testable that was new.
- Data miner: screened 123 strategies in 570s; 0 could not be scored; 97 had enough trades (needs 40 early and 25 later; the most seen were 11008 and 6904); best weaker-half profit factor 1.34; 6 above 1.0 went to the lab. Slowest screen: 176s (XAUUSD 3m).
- The data search found nothing worth testing this cycle.
- The language model is unavailable (BudgetExceeded: configured LLM daily or monthly spend cap reached).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._