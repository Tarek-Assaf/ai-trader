# Strategy discovery cycle 20261206T234815Z

Discovery: read 17 sources, tested 23 strategies, none passed Gate 1. Closest: mined #4 (screen PF 1.01) on NSXUSD 5m (OOS PF 1.22, trades 409; out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #4 (screen PF 1.01) | NSXUSD | 5m | 1.22 | 1.22 | 409 | 4.96 | out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| filtered mined #4 (screen PF 1.01) | NSXUSD | 5m | 1.10 | 1.10 | 236 | 2.01 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| refined refined modified modified refined modified XAU 5m prior-day-low reclaim  | NSXUSD | 5m | 1.04 | 1.04 | 233 | 0.59 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| refined modified modified refined modified XAU 5m prior-day-low reclaim long wit | XAUUSD | 5m | 1.00 | 1.00 | 161 | 0.32 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| mined #2 (screen PF 1.13) | NSXUSD | 5m | 1.00 | 1.00 | 397 | 1.27 | out_of_sample_profit_factor_below_gate,neighbor_parameters_not_profitable,adjusted_significance_failed |
| modified refined modified modified refined modified XAU 5m prior-day-low reclaim | XAUUSD | 5m | 0.98 | 0.98 | 167 | 0.32 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| mined #3 (screen PF 1.09) | NSXUSD | 5m | 0.95 | 0.95 | 387 | 1.20 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,adjusted_significance_failed |
| refined modified modified refined modified XAU 5m prior-day-low reclaim long wit | NSXUSD | 5m | 0.88 | 0.88 | 280 | 1.29 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #4 (screen PF 1.01) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: london (PF 1.176, 228 trades)
- volatility regime: normal_volatility (PF 1.166, 105 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, cost_stress, exit_reasons, holding_time, overview, streaks_and_drawdown, walk_forward_stability.

Modified and merged versions tested:

| Version | How | OOS PF | Holdout PF | Trades | Verdict |
|---|---|---|---|---|---|
| filtered mined #4 (screen PF 1.01) | study | 1.10 | 1.10 | 236 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few |

### mined #2 (screen PF 1.13) (NSXUSD 5m, rejected)

Paper trade mined #2 long on NSXUSD during high-performing hours and sessions, maintaining strict ATR-based stop-loss and profit target discipline.
Confidence: medium; paper-ready: yes.

Trade when:
- During high-performing evening sessions (19h and 20h UTC)
- When market volatility is normal or trending up
- During active New York session hours

Stay out when:
- During low-liquidity Asian or early European hours
- When trend regime is ranging or choppy
- During high-impact macroeconomic news releases

Risks:
- Always use the defined ATR-based stop loss
- Limit maximum daily drawdown per paper trading rules
- Monitor transaction costs relative to realized edge

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, cost_stress, exit_reasons, holding_time, overview, walk_forward_stability.

### refined refined modified modified refined modified XAU 5m prior-day-low reclaim  (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- volatility regime: high_volatility (PF 1.198, 147 trades)

Stay out when:
- volatility regime: normal_volatility (PF 0.65, 86 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### refined modified modified refined modified XAU 5m prior-day-low reclaim long wit (XAUUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Stay out when:
- session: asia (PF 0.141, 34 trades)
- session: london (PF 0.253, 130 trades)
- session: new_york (PF 0.338, 95 trades)
- trend regime: ranging (PF 0.277, 82 trades)
- trend regime: trending_down (PF 0.146, 69 trades)
- volatility regime: high_volatility (PF 0.321, 71 trades)

Risks:
- Not shown to survive doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to detailed intraday order book and tick‑by‑tick trade data for NSXUSD to validate session‑specific hypotheses.
- Access to detailed session‑level trade logs and intra‑day volatility metrics for NSXUSD would help refine entry filters and exit distances.
- Explore finer granularities of volatility regimes and holding times.
- Additional intraday volume and order book imbalance metrics would help refine entry filters.
- Additional multi-timeframe confirmation indicators and finer cost modeling would help improve strategy robustness.
- Additional order book imbalance and intraday tick-level volume metrics would help refine entry timing.

## Why strategies were rejected

- too_few_trades,too_few_out_of_sample_trades,out_: 13
- too_few_out_of_sample_trades,out_of_sample_profi: 5
- out_of_sample_profit_factor_below_gate,walk_forw: 3
- out_of_sample_profit_factor_below_gate,neighbor_: 2

## What the agent learned

- All three prior attempts were the same short fade of a prior-day-high sweep in London during ranging regimes, with RSI>60 and an inverted-shape candle, and no metrics were recorded. They likely failed on too few trades from stacked filters (5 conditions plus session and regime), and on wide or fixed exits that ignore price structure. Variants loosen the filters, change session and regime, add trailing exits, and test a long mirror on the prior-day low.
- Failed strategies suffered from negative net PnL, high transaction costs relative to gross edge, low win rates, and poor out-of-sample performance. Successful modifications require robust session and regime filters, stricter entry confirmations, and optimized risk-to-reward parameters.
- mined #2 (screen PF 1.13): Paper trade mined #2 long on NSXUSD during high-performing hours and sessions, maintaining strict ATR-based stop-loss and profit target discipline.
- mined #2 (screen PF 1.13): Paper trade mined #2 long on NSXUSD during high-performing hours and sessions, maintaining strict ATR-based stop-loss and profit target discipline.
- mined #2 (screen PF 1.13): Paper trade mined #2 long on NSXUSD during high-performing hours and sessions, maintaining strict ATR-based stop-loss and profit target discipline.
- mined #2 (screen PF 1.13): Paper trade mined #2 long on NSXUSD during high-performing hours and sessions, maintaining strict ATR-based stop-loss and profit target discipline.
- Most rejections this cycle: too_few_trades,too_few_out_of_sample_trades,out_ (13 of 23).

## Sources read

- [When is truncated stop loss optimal?](https://arxiv.org/abs/2408.12933v1) (arxiv)
- [Lunar Laser Ranging Science](https://arxiv.org/abs/gr-qc/0411095v1) (arxiv)
- [MicroRNAs -- targeting and target prediction](https://arxiv.org/abs/1507.01804v2) (arxiv)
- [Radiative Corrections to Fixed Target Moller Scattering Including Hard Bremsstrahlung Effects](https://arxiv.org/abs/hep-ph/0210259v2) (arxiv)
- [Applications of uniform asymptotic regularity to fixed point theorems](https://arxiv.org/abs/1511.04069v2) (arxiv)
- [Visitor trail attribute expectations for a proposed heritage trail: potential impacts for an integrated resource management regime](https://doi.org/10.24124/1999/bpgub115) (openalex)
- [Turbulent boundary layer trailing-edge noise: Theory, computation, experiment, and application](https://doi.org/10.1016/j.paerosci.2021.100737) (openalex)
- [Exchange rate regime choice](https://doi.org/10.2298/pan0603313b) (openalex)
- [Condensation trails from biofuels/kerosene blends scoping study](https://openalex.org/W2736329876) (openalex)
- [Constraints for non-zero secondary loadings in confirmatory factor analysis](https://arxiv.org/abs/1503.03405v2) (arxiv)
- [Bridging a Gap in SAR-ATR: Training on Fully Synthetic and Testing on Measured Data](https://doi.org/10.1109/jstars.2021.3059991) (openalex)
- [Training SAR-ATR Models for Reliable Operation in Open-World Environments](https://doi.org/10.1109/jstars.2021.3068944) (openalex)
- [Sophisticated ATR Correction at Arbitrary Incidence Angles and Polarization](https://doi.org/10.1021/acsmeasuresciau.6c00378) (openalex)
- [Intangibles strategy, appropriability regimes and firm innovation performance](https://doi.org/10.82444/warw.33813349) (openalex)
- [The impact of stormwater source-control strategies on the (low) flow regime of urban catchments](https://doi.org/10.2166/wst.2013.772) (openalex)
- [Evaluating Structured Strategy Backtests: Peer Benchmarks, Regime Timing, and Live Performance](https://doi.org/10.48550/arxiv.2604.18821) (openalex)
- [Political Strategies and Regime Survival in Egypt](https://doi.org/10.71889/5fylantbak.29869154) (openalex)

## Notes

- Data miner: screened 119 strategies in 802s; 0 could not be scored; 91 had enough trades (needs 40 early and 25 later; the most seen were 27535 and 18388); best weaker-half profit factor 1.21; 4 above 1.0 went to the lab. Slowest screen: 178s (XAUUSD 3m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._