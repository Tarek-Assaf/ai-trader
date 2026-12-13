# Strategy discovery cycle 20261212T235052Z

Discovery: read 2 sources, tested 29 strategies, none passed Gate 1. Closest: modified modified EMA trend filter on NSXUSD 5‑min during New York session on NSXUSD 5m (OOS PF 61.18, trades 3; too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| modified modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 61.18 | 61.18 | 3 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 54.54 | 54.54 | 5 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 44.56 | 44.56 | 6 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 42.48 | 42.48 | 8 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 34.23 | 34.23 | 3 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 32.77 | 32.77 | 6 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified modified EMA trend filter on NSXUSD 5‑min during New York session | NSXUSD | 5m | 31.20 | 31.20 | 10 | 6.30 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |
| modified Range compression breakout on NSXUSD 3‑min during Asia session | NSXUSD | 3m | 30.91 | 30.91 | 4 | 6.31 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,profit_concentration_above_gate,adjusted_significance_failed |

## Studies and how to trade them (paper only)

### modified modified EMA trend filter on NSXUSD 5‑min during New York session (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_session, concentration, exit_reasons, holding_time, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified EMA trend filter on NSXUSD 5‑min during New York session (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified EMA trend filter on NSXUSD 5‑min during New York session (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to intraday tick data for NSXUSD to evaluate trade frequency and volatility regimes.
- Support for multi-timeframe confirmation rules and volume-based indicators.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,walk: 19
- out_of_sample_profit_factor_below_gate,walk_forw: 7
- out_of_sample_profit_factor_below_gate,adjusted_: 2
- out_of_sample_profit_factor_below_gate: 1

## What the agent learned

- The tested strategies failed due to low trade frequency, heavy profit concentration, or poor out-of-sample performance. Strategies need proper session filtering, robust regime filters, and appropriate stop exits without hardcoded position sizes or limits.
- All three rejected strategies suffered from too few trades and out‑of‑sample evidence, with profit concentrated in a single NY trade and many stops hitting early. The 1‑2 ATR stops were too tight for the NSXUSD volatility, and no session or regime filters limited trades to favorable market conditions. Adding NY session or trending‑up regime filters, extra entry signals, and wider or trailing stops should increase trade count, reduce stop‑losses, and spread profit across sessions.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,walk (19 of 29).

## Sources read

- [The Observer Barrier: A Five-Step Methodology for Constraining Microscopic Observation Theory via Macroscopic Collapse Chain Evidence](https://doi.org/10.5281/zenodo.19601668) (openalex)
- [NSD Research Series: A Reading Guide and Paper Map (v5)](https://doi.org/10.5281/zenodo.19473096) (openalex)

## Notes

- Market study (2026-12-08T20:38:52.436415+00:00): 0 reactions beat random bars, 90 measured as noise.
- Data miner: screened 136 strategies in 659s; 0 could not be scored; 113 had enough trades (needs 40 early and 25 later; the most seen were 30391 and 19001); best weaker-half profit factor 1.32; 6 above 1.0 went to the lab. Slowest screen: 180s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._