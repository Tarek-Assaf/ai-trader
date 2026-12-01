# Strategy discovery cycle 20261130T183712Z

Discovery: read 12 sources, tested 31 strategies, none passed Gate 1. Closest: Short-horizon reversal after stretched candles, low trend strength on NSXUSD 1m (OOS PF -, trades 62116; out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| Short-horizon reversal after stretched candles, low trend strength | NSXUSD | 1m | - | - | 62116 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| Short-horizon reversal after stretched candles, low trend strength | XAUUSD | 3m | - | - | 5331 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | NSXUSD | 1m | - | - | 70879 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | NSXUSD | 1m | - | - | 51151 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | NSXUSD | 1m | - | - | 60171 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | NSXUSD | 1m | - | - | 25907 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | XAUUSD | 3m | - | - | 5826 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified Short-horizon reversal after stretched candles, low trend strength | XAUUSD | 3m | - | - | 4746 | - | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,cost_stress_failed |

## Studies and how to trade them (paper only)

### Candle-shape exhaustion reversals at 5 minutes (XAUUSD 5m, rejected)

No plan written.
Confidence: low; paper-ready: no.

Measured: by_hour, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified Short-horizon reversal after stretched candles, low trend stre (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.035, 3241 trades)
- session: closed (PF 0.026, 767 trades)
- session: london (PF 0.039, 2820 trades)
- session: new_york (PF 0.058, 3114 trades)
- trend regime: ranging (PF 0.041, 8118 trades)
- volatility regime: high_volatility (PF 0.11, 2718 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified Short-horizon reversal after stretched candles, low trend stre (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.106, 2858 trades)
- session: closed (PF 0.116, 675 trades)
- session: london (PF 0.171, 2480 trades)
- session: new_york (PF 0.192, 2738 trades)
- trend regime: ranging (PF 0.14, 7151 trades)
- volatility regime: high_volatility (PF 0.319, 2345 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### refined modified Short-horizon reversal after stretched candles, low trend stren (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: closed (PF 1.26, 273 trades)

Stay out when:
- session: asia (PF 0.844, 1806 trades)
- session: london (PF 0.842, 3006 trades)
- session: new_york (PF 0.929, 2549 trades)
- trend regime: trending_down (PF 0.91, 189 trades)
- trend regime: trending_up (PF 0.906, 5046 trades)
- volatility regime: normal_volatility (PF 0.835, 3240 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Please share the StrategySpec field reference with example specs, so I can write valid modifications. Per-trade cost as a multiple of ATR in the overview would help. Session-filtered and 15m/1h bars would also help.
- A StrategySpec schema with worked examples would help me write valid specs. Per-market cost per trade shown as a multiple of ATR at each timeframe would let me filter out timeframes where costs are too high. Data for higher timeframes (15m, 1h) would also help.
- Per-trade cost and spread by hour so I can avoid costly sessions. A tool to report gross PnL before costs for each spec. Higher-timeframe (15m/1h) data and a trailing-stop exit type would also help.
- A StrategySpec schema or example list of available indicators and exit types would help me write valid variants. A gross-versus-cost PnL breakdown per trade, and data on spreads by session, would also help.
- A reference of the StrategySpec fields and indicators would help. Per-trade gross versus cost breakdowns, and session-open or prior-day-range features, would help test continuation and breakout ideas.
- An example valid StrategySpec JSON (available indicators, entry and stop fields) would help me write correct modifications. A per-trade gross-versus-cost breakdown and a trades-per-day figure in results would also help. Spread or cost data by hour would let me avoid expensive sessions.
- A tool that reports gross versus net PnL per trade and the cost-to-average-move ratio by timeframe would help. So would the StrategySpec schema with the allowed indicators, and higher-timeframe data (15m, 1h) for trend and breakout tests.
- Please show the StrategySpec schema, with its indicator names and exit types, so I stop guessing field names. A per-trade gross-versus-cost breakdown by market and timeframe would also help. Longer-timeframe data (15m and 1h) would help too, since costs matter far less there.
- Per-trade cost-to-average-move ratio in the overview, a minimum-trades-per-day filter preview before testing, and higher-timeframe (15m/1h) data for trend-following specs.
- Please provide the StrategySpec schema, or a list of the valid indicators and exit types, so I can write specs that validate. A per-trade gross-versus-cost breakdown, and data on spreads by hour, would help me pick sessions where costs are low.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 30
- too_few_trades,too_few_out_of_sample_trades,out_: 1

## What the agent learned

- All three rejected specs had gross PnL near zero and lost only to costs. NSXUSD at 1m made 35-40 trades a day against about 4.0 cost per trade, and XAUUSD at 3m had a 2.9% win rate. Tight 0.6-1.2 ATR exits on fast timeframes cannot beat costs. Next: move to 5m, use rarer extremes, and use wider stops and targets so each trade's move is large relative to its cost. Also try a trend-continuation variant, since reversal gross was negative.
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (30 of 31).

## Sources read

- [Short-horizon mean reversion in cryptocurrency markets: a matched cross-market measurement](https://arxiv.org/abs/2608.21888v1) (arxiv)
- [ReVersion: Diffusion-Based Relation Inversion from Images](https://arxiv.org/abs/2303.13495v2) (arxiv)
- [VWAP Execution as an Optimal Strategy](https://arxiv.org/abs/1408.6118v4) (arxiv)
- [Algorithm-Based Intraday Trading Strategies and their Market Impact](https://doi.org/10.2139/ssrn.3785503) (openalex)
- [Spread Trading in Brent Crude Futures - A stochastic approach to intraday calendar spread trading](https://openalex.org/W2914589281) (openalex)
- [Intraday Momentum : Day trading on the gold futures market using Opening Range Breakouts and GARCH](https://openalex.org/W1456285475) (openalex)
- ["Beat the Market" Revisited An Independent Replication and Statistical Audit of an Intraday Momentum Strategy](https://doi.org/10.2139/ssrn.7323419) (openalex)
- [Extension of Fill's perfect rejection sampling algorithm to general chains](https://arxiv.org/abs/math/0105252v1) (arxiv)
- [Extension of Fill's perfect rejection sampling algorithm to general chains (Extended abstract)](https://arxiv.org/abs/math/0106002v1) (arxiv)
- [An interesting spectral gap problem, from Jim Fill](https://arxiv.org/abs/2508.12557v1) (arxiv)
- [Gap opening in graphene by simple periodic inhomogeneous strain](https://arxiv.org/abs/1104.0314v2) (arxiv)
- [Price Gaps and Volatility: Do Weekend Gaps Tend to Close?](https://doi.org/10.3390/jrfm18030132) (openalex)

## Notes

- The model returned unusable output for discovery_analyst.

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._