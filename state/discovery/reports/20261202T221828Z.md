# Strategy discovery cycle 20261202T192446Z

Discovery: read 12 sources, tested 22 strategies, none passed Gate 1. Closest: modified modified modified modified modified refined modified XAU 5m prior-day-l on XAUUSD 3m (OOS PF 1000000.00, trades 17; too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| modified modified modified modified modified refined modified XAU 5m prior-day-l | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.06 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified modified modified refined modified XAU 5m prior-day-l | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.05 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified modified modified modified refined modified XAU 5m pr | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.05 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified modified modified modified refined modified XAU 5m pr | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.06 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified modified modified modified refined modified XAU 5m pr | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.06 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified modified modified modified modified refined modified XAU 5m pr | XAUUSD | 3m | 1000000.00 | 1000000.00 | 17 | 0.05 | too_few_trades,too_few_out_of_sample_trades,walk_forward_share_below_gate,too_few_profitable_regimes,profit_concentration_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| Downtrend short XAUUSD 3‑min | XAUUSD | 3m | 1.05 | 1.05 | 643 | 0.99 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| Trend-adjusted long NSXUSD 5‑min | NSXUSD | 5m | 1.00 | 1.00 | 503 | 2.34 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### Downtrend short XAUUSD 3‑min (XAUUSD 3m, rejected)

Paper-trade the XAUUSD 3-minute downtrend short only when trend, rejection, and momentum agree. The historical evidence is weak, so this should be a small, conditional test with many stand-asides and an early stop if performance deteriorates.
Confidence: low; paper-ready: yes.

Trade when:
- Wait for a clear XAUUSD 3-minute downtrend: price below a short EMA with lower highs and lower lows.
- Require rejection from prior-day high, opening-range high, or a recent swing high instead of chasing extension.
- Enter short on a bearish 3-minute close after the rejection, preferably with RSI below 55 or turning down.
- Place the stop just above the rejection high or about 1.2 ATR, whichever gives the tighter risk.
- Target about 2.5 ATR, the prior-day low, or trail the stop after price moves 1.5 ATR in favor.
- Exit by the end of the New York session or after about 12 bars if the trade is not working.

Stay out when:
- Price is ranging, flat, or making overlapping bars without a clear downtrend.
- Volatility is abnormally high or a major news release is imminent.
- The required stop is too wide relative to the realistic target.
- The prior-day high is far away and no nearby rejection level exists.
- The session is closed, illiquid, or gapping disorderly.

Risks:
- The strategy failed robustness gates, so treat this as a paper experiment rather than a validated edge.
- Use minimum size and cap daily loss tightly.
- Stop the test after three consecutive losses or a predefined drawdown breach.
- XAUUSD slippage and spread widening can erase a thin edge.
- Review at least 30 paper trades before considering any real-money use.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified modified modified modified modified refined modified XAU 5m pr (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified modified modified modified modified refined modified XAU 5m pr (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### modified modified modified modified modified refined modified XAU 5m prior-day-l (XAUUSD 3m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to high‑resolution (tick‑level) XAUUSD intraday data covering the past 6‑12 months, including session timestamps and volatility regime labels.
- Access to up‑to‑date ATR and session filter data for XAUUSD.
- Access to detailed per‑trade logs for XAUUSD 3‑minute bars to verify entry timing and exit execution.
- Per-trade regime and session tagging for rejected strategies, plus longer history or extra markets, to give out-of-sample splits enough trades.
- Access to detailed intraday volume and order‑flow data for the New York session to better assess entry signal reliability.
- A per-trade export of the rejected strategies, plus tick or spread data, would show which filters kill trade count and whether costs drive the out-of-sample failures.
- A per-trade export with entry context (session, regime, distance from VWAP) would help find where the edge concentrates; the strategies listed have no measured results yet.
- Access to intraday XAUUSD tick data for precise ATR calculation.
- Tick-level spread and slippage by session would improve cost-stress realism.
- A tick- or spread-aware cost model and a rolling-window regime classifier output (per-bar regime labels) would help me tell whether losses come from costs on 3-minute gold or from a lack of edge.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 14
- too_few_trades,too_few_out_of_sample_trades,walk: 6
- out_of_sample_profit_factor_below_gate,walk_forw: 2

## What the agent learned

- Prior-day-high rejection shorts on XAUUSD in London/ranging never showed metrics, and widening the target (5.6 to 16.9 ATR) did not help, so exit tuning is not the cause. Entry logic is likely over-constrained (4 stacked conditions plus RSI>60 in a ranging regime, which rarely coexist) and the pattern is thin. Try fewer conditions, different sessions (new_york), trend-aligned or high-volatility regimes, and tighter time stops with realistic 2-3 ATR targets.
- Gate 1 failures were mainly due to too few trades, insufficient out‑of‑sample evidence, and a lack of profitable regimes. Adding a trend‑based regime filter, widening session coverage, and tightening the risk‑reward (stop/target) improves trade frequency and win‑rate.
- Downtrend short XAUUSD 3‑min: Paper-trade the XAUUSD 3-minute downtrend short only when trend, rejection, and momentum agree. The historical evidence is weak, so this should be a small, conditional test with many stand-asides and an early stop if per
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (14 of 22).

## Sources read

- [High-field 1/f noise in hBN-encapsulated graphene transistors](https://arxiv.org/abs/2301.12957v2) (arxiv)
- [Minkowski dimension and explicit tube formulas for $p$-adic fractal strings](https://arxiv.org/abs/1603.09409v4) (arxiv)
- [Fractal Tube Formulas for Compact Sets and Relative Fractal Drums: Oscillations, Complex Dimensions and Fractality](https://arxiv.org/abs/1604.08014v5) (arxiv)
- [Variable Topology on Fractal Manifold](https://arxiv.org/abs/1101.4561v2) (arxiv)
- [A stochastic diffusion process for the Dirichlet distribution](https://arxiv.org/abs/1303.0217v2) (arxiv)
- [Inaccessibility in public transit networks: A study of the London and New York City subway networks](https://arxiv.org/abs/2512.03766v2) (arxiv)
- [Time Series Analysis and Correlation of Subway Turnstile Usage and COVID-19 Prevalence in New York City](https://arxiv.org/abs/2008.08156v2) (arxiv)
- [Fast First-Order Algorithm for Large-Scale Max-Min Fair Multi-Group Multicast Beamforming](https://arxiv.org/abs/2107.07540v3) (arxiv)
- [The extended 1-perfect trades in small hypercubes](https://arxiv.org/abs/1512.03421v3) (arxiv)
- [Generative Dataset Distillation using Min-Max Diffusion Model](https://arxiv.org/abs/2503.18626v1) (arxiv)
- [Volatility Forecasts with Market Trends](https://arxiv.org/abs/2606.20145v2) (arxiv)
- [Where Backtests and Live Trading Part Ways: Six Defects from One Intraday System](https://arxiv.org/abs/2610.21846v1) (arxiv)

## Notes

- The data search found nothing worth testing this cycle.

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._