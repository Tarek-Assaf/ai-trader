# Strategy discovery cycle 20261208T221725Z

Discovery: read 8 sources, tested 15 strategies, none passed Gate 1. Closest: modified modified NSXUSD 1‑min oversold SMA‑RSI long on NSXUSD 1m (OOS PF 0.89, trades 12138; out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| modified modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.89 | 0.89 | 12138 | 48.28 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.86 | 0.86 | 16528 | 66.11 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.85 | 0.85 | 18943 | 78.08 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.79 | 0.79 | 22151 | 87.72 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.78 | 0.78 | 24634 | 101.64 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.77 | 0.77 | 23612 | 94.49 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.72 | 0.72 | 25531 | 103.15 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified NSXUSD 1‑min oversold SMA‑RSI long | NSXUSD | 1m | 0.71 | 0.71 | 29933 | 119.37 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### modified modified NSXUSD 1‑min oversold SMA‑RSI long (NSXUSD 1m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.743, 4492 trades)
- session: closed (PF 0.94, 441 trades)
- session: london (PF 0.794, 6056 trades)
- session: new_york (PF 0.827, 5586 trades)
- trend regime: ranging (PF 0.799, 3635 trades)
- trend regime: trending_down (PF 0.811, 8498 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_session, by_trend_regime, cost_stress, exit_reasons, overview.

### modified modified NSXUSD 1‑min oversold SMA‑RSI long (NSXUSD 1m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.687, 6307 trades)
- session: closed (PF 0.758, 579 trades)
- session: london (PF 0.742, 8097 trades)
- session: new_york (PF 0.788, 7470 trades)
- trend regime: ranging (PF 0.721, 4411 trades)
- trend regime: trending_down (PF 0.764, 12111 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified NSXUSD 1‑min oversold SMA‑RSI long (NSXUSD 1m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.611, 7645 trades)
- session: closed (PF 0.683, 632 trades)
- session: london (PF 0.702, 8919 trades)
- session: new_york (PF 0.753, 8207 trades)
- trend regime: ranging (PF 0.719, 5424 trades)
- trend regime: trending_down (PF 0.701, 13512 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Add support for custom session-based volatility breakout indicators.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 12
- too_few_trades,too_few_out_of_sample_trades,out_: 3

## What the agent learned

- The strategy failed across all metrics due to a low win rate (33.5%), excessive trading frequency (~14 trades per day), and an unfavorable stop-to-target ratio where stops were hit at a massive loss compared to targets. Cost stress analysis shows transaction costs severely degrade performance, and out-of-sample results failed completely.
- The three NSXUSD 1‑min SMA‑RSI long strategies all lost money. Profit factor stays below 1, draw‑down exceeds the 78% gate and cost‑stress makes net negative. Losses are driven by frequent stop‑loss hits (large negative avg pnl) while targets are rarely reached. Lack of regime or session filters lets the system trade in non‑trending or low‑volatility periods. Adding filters (trending_up, New York session) and tighter stops or trailing exits reduces exposure and improves PF.
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (12 of 15).

## Sources read

- [Criteria for the absence of arbitrage in general diffusion markets](https://arxiv.org/abs/2306.11470v2) (arxiv)
- [Building Trust Takes Time: Limits to Arbitrage for Blockchain-Based Assets](https://arxiv.org/abs/1812.00595v4) (arxiv)
- [Asymptotic arbitrage in the Heston model](https://arxiv.org/abs/1302.6491v2) (arxiv)
- [Client Challenge](https://www.jstor.org/stable/10.1080/00036846.2019.1576234) (web)
- [Exploring new treatment strategies for mature T-cell neoplasms based on genetic alterations](https://doi.org/10.53846/goediss-10716) (openalex)
- [Network-based elucidation of colon cancer drug resistance mechanisms by phosphoproteomic time-series analysis](https://doi.org/10.1038/s41467-024-47957-3) (openalex)
- [Building an ex vivo model of breast cancer lung metastasis](https://openalex.org/W2968498368) (openalex)
- [Characterisation of a novel group B oncolytic adenovirus, ColoAd1](https://openalex.org/W7225211705) (openalex)

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- Data miner: screened 126 strategies in 815s; 0 could not be scored; 106 had enough trades (needs 40 early and 25 later; the most seen were 6552 and 4258); best weaker-half profit factor 0.99; 0 above 1.0 went to the lab. Slowest screen: 177s (XAUUSD 3m).
- The data search found nothing worth testing this cycle.

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._