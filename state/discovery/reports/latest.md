# Strategy discovery cycle 20261201T213827Z

Discovery: read 18 sources, tested 36 strategies, none passed Gate 1. Closest: modified refined modified XAU 5m prior-day-low reclaim long with trailing exit on XAUUSD 5m (OOS PF 1000000.00, trades 12; too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| modified refined modified XAU 5m prior-day-low reclaim long with trailing exit | XAUUSD | 5m | 1000000.00 | 1000000.00 | 12 | 0.02 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified refined modified XAU 5m prior-day-low reclaim long with trailing exit | XAUUSD | 5m | 1000000.00 | 1000000.00 | 12 | 0.02 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified refined modified XAU 5m prior-day-low reclaim long with trailing exit | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.04 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified refined modified XAU 5m prior-day-low reclaim long with traili | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.05 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified refined modified XAU 5m prior-day-low reclaim long with traili | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.04 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified refined modified XAU 5m prior-day-low reclaim long with traili | XAUUSD | 5m | 1000000.00 | 1000000.00 | 12 | 0.02 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified refined modified XAU 5m prior-day-low reclaim long with traili | XAUUSD | 5m | 1000000.00 | 1000000.00 | 12 | 0.02 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified refined modified XAU 5m prior-day-low reclaim long with traili | XAUUSD | 5m | 1000000.00 | 1000000.00 | 12 | 0.03 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### modified modified modified XAUUSD Asia-range breakout continuation into London,  (XAUUSD 5m, rejected)

No plan written.
Confidence: low; paper-ready: no.

Measured: by_session, by_trend_regime, by_volatility_regime, by_year, concentration, cost_stress, exit_reasons, overview, parameter_sensitivity, walk_forward_stability.

### modified modified refined modified XAU 5m prior-day-low reclaim long with traili (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified refined modified XAU 5m prior-day-low reclaim long with trailing exit (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified refined modified XAU 5m prior-day-low reclaim long with traili (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Longer tick or 1m history for XAUUSD and a way to run walk-forward with more folds would help diagnose the Asia-range breakout's instability.
- Per-trade gross edge before costs broken out by session and direction, and a trade-count estimate before running a spec, so I can size filters to reach the sample gate.
- A per-regime trade-count breakdown with confidence intervals, and a tool to report how many distinct days/weeks the trades span, would help separate real edge from clustering.
- Gross-vs-net PnL decomposition per direction, and a tick-level spread/cost model for XAUUSD to replace the provisional one.
- A per-trade export with entry time and regime tags, and a tool to scan filter loosening versus trade count automatically, would let me find the sample-size and edge trade-off faster.
- Per-trade gross-vs-cost breakdown by direction and a way to compare long vs short side of the same setup in one measurement.
- A longer 1m/3m history for XAUUSD and a tool to show why the OOS split has so few trades would help.
- Tick-level or spread data per session to calibrate costs; a per-trade gross-vs-cost breakdown.
- A tool to report the per-regime trade counts alongside PF would help, and a longer history for XAUUSD to raise out-of-sample trade counts.
- Per-trade gross vs cost breakdown by session and hour, and a tick-level spread model for XAUUSD to judge whether costs are overstated.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,walk: 14
- too_few_trades,too_few_out_of_sample_trades,out_: 12
- out_of_sample_profit_factor_below_gate,walk_forw: 8
- too_few_out_of_sample_trades,out_of_sample_profi: 2

## What the agent learned

- All three prior specs paired contradictory context: the prior-day-high fade required a ranging regime with a high-RSI exhaustion setup, the Asia breakout ran long in a trending_down regime with the Asia session filter, and the Bollinger long was gated to trending_down. Aligning regime with trade direction, using the London session for breakouts, and using realistic reward-to-risk exits should raise trade count and edge.
- The XAU prior-day-high rejection short is over-filtered (ranging + london + 4 conditions), yielding only 12-17 trades over 5+ years, so it fails every gate on sample size and is not robust to neighbors. Gross edge is about zero or tiny against a 1.6 cost per trade, and changing stop/target distances does not help. Next: loosen the regime and session filters and drop the RSI condition to raise trade count, use a 1m or 3m timeframe, and add a time stop and a wider target-to-cost ratio.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,walk (14 of 36).

## Sources read

- [Overnight and intraday price discovery in panic period: evidence from COVID-19](https://doi.org/10.1080/1351847x.2026.2731931) (openalex)
- [Cryptocurrency volatility forecasting using commonality in intraday volatility](https://doi.org/10.1145/3604237.3626912) (openalex)
- [The effects of vix index values on returns of bist-100 index](https://openalex.org/W3217746786) (openalex)
- [The Momentum & Trend-Reversal as Temporal Market Anomalies](https://doi.org/10.5539/ijef.v9n5p1) (openalex)
- [Night trading and market quality: Evidence from Chinese and US precious metal futures markets](https://doi.org/10.1002/fut.22147) (openalex)
- [The Pre-FOMC Announcement Drift](https://doi.org/10.1111/jofi.12196) (openalex)
- [FOMC Announcements and Predictable Returns](https://doi.org/10.2139/ssrn.2538707) (openalex)
- [Investor emotions and earnings announcements](https://doi.org/10.1016/j.jbef.2021.100474) (openalex)
- [Monetary Momentum](https://doi.org/10.3386/w24748) (openalex)
- [Challenging the Efficient Market Hypothesis: A Novel India VIX-RSI Composite and its Predictive Power in a Multivariate ARDL Framework](https://doi.org/10.12688/f1000research.176007.2) (openalex)
- [Empirical Asset Pricing with Equity Tail Risk](https://doi.org/10.33915/etd.4123) (openalex)
- [Thirty Years of Academic Finance](https://doi.org/10.48550/arxiv.2112.14902) (openalex)
- [Evidence that weak-form capital market efficiency does not hold](https://openalex.org/W2765716448) (openalex)
- [Investment and Trading](https://openalex.org/W2949060623) (openalex)
- [Forecast-to-Fill: Benchmark-Neutral Alpha and Billion-Dollar Capacity in Gold Futures (2015-2025)](https://doi.org/10.48550/arxiv.2511.08571) (openalex)
- [Predictive modeling of foreign exchange trading signals using machine learning techniques](https://doi.org/10.33138/2957-0506.2024.10.446) (openalex)
- [Development and Evaluation of Trading Strategies in Financial Markets](https://openalex.org/W7165498828) (openalex)
- [QFRS: quantitative finance reporting standards for forecasting, evaluation and trading claims](https://doi.org/10.1007/s10462-026-11664-w) (openalex)

## Notes

- The model returned unusable output for discovery_researcher.
- The data search found nothing worth testing this cycle.

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._