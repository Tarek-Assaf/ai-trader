# Strategy discovery cycle 20261204T231332Z

Discovery: read 11 sources, tested 27 strategies, none passed Gate 1. Closest: mined #2 (screen PF 1.44) on NSXUSD 5m (OOS PF 1.10, trades 207; too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed).

## Passed Gate 1

None this cycle.

## Closest misses

| Strategy | Market | TF | OOS PF | Holdout PF | Trades | Max DD | Verdict |
|---|---|---|---|---|---|---|---|
| mined #2 (screen PF 1.44) | NSXUSD | 5m | 1.10 | 1.10 | 207 | 0.57 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #5 (screen PF 1.28) | NSXUSD | 5m | 1.09 | 1.09 | 232 | 0.51 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #6 (screen PF 1.26) | NSXUSD | 5m | 1.08 | 1.08 | 441 | 0.61 | out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #4 (screen PF 1.37) | NSXUSD | 5m | 1.08 | 1.08 | 205 | 0.57 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #3 (screen PF 1.40) | NSXUSD | 5m | 1.05 | 1.05 | 198 | 0.96 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| mined #1 (screen PF 1.51) | NSXUSD | 5m | 1.04 | 1.04 | 211 | 0.45 | too_few_trades,too_few_out_of_sample_trades,out_of_sample_profit_factor_below_gate,too_few_profitable_regimes,adjusted_significance_failed |
| modified modified Cross‑Market Regime Short (NSXUSD 3m) | NSXUSD | 3m | 0.78 | 0.78 | 5371 | 29.55 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |
| modified modified Cross‑Market Regime Short (NSXUSD 3m) | NSXUSD | 3m | 0.77 | 0.77 | 7145 | 33.20 | out_of_sample_profit_factor_below_gate,walk_forward_share_below_gate,too_few_profitable_regimes,backtest_drawdown_above_gate,neighbor_parameters_not_profitable,adjusted_significance_failed,cost_stress_failed |

## Studies and how to trade them (paper only)

### mined #2 (screen PF 1.44) (NSXUSD 5m, rejected)

Paper-trade the long NSXUSD 5-minute strategy only as a low-confidence setup. The measured version works best with wider stop and target distances, especially around 1.5x the tested exit distance, but the strategy has too few trades and weak out-of-sample performance. Treat it as experimental, not as a validated system.
Confidence: low; paper-ready: no.

Trade when:
- Only consider long entries on NSXUSD 5-minute bars.
- Require the market to be in a supportive trend or normal-volatility context rather than a clearly ranging or high-volatility state.
- Prefer entries where price is holding above a short-term moving average or prior-session support.
- Use the wider exit setting near 1.5x tested stop and target distance as the baseline paper setup.
- Take the trade only if the setup appears during a liquid session and not near session close.

Stay out when:
- Stay out when volatility is unusually high or the range is erratic.
- Stay out when price is choppy and failing to hold above short-term support.
- Stay out if the setup occurs in a session with poor liquidity.
- Stay out after a cluster of losses or when the market structure becomes unstable.
- Stay out if the trade would require a stop distance far beyond the tested range.

Risks:
- Out-of-sample profit factor is weak, so position risk should remain very small.
- Trade count is low, so results can be noisy and may not repeat.
- The best parameter setting still depends on a limited sample.
- Do not scale up until more out-of-sample evidence appears.

Measured: by_hour, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #5 (screen PF 1.28) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.353, 219 trades)
- trend regime: ranging (PF 1.307, 232 trades)
- volatility regime: high_volatility (PF 1.302, 135 trades)
- volatility regime: normal_volatility (PF 1.32, 97 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

### mined #6 (screen PF 1.26) (NSXUSD 5m, rejected)

Plan from measured buckets only (the model was unavailable).
Confidence: low; paper-ready: no.

Trade when:
- session: new_york (PF 1.546, 201 trades)
- trend regime: ranging (PF 1.326, 441 trades)
- volatility regime: high_volatility (PF 1.494, 133 trades)
- volatility regime: normal_volatility (PF 1.164, 308 trades)

Risks:
- Survives doubled costs.

Measured: by_hour, by_month, by_session, by_trend_regime, by_volatility_regime, by_weekday, by_year, concentration, cost_stress, exit_reasons, holding_time, monte_carlo, overview, parameter_sensitivity, streaks_and_drawdown, walk_forward_stability.

## What the agent asked for

- Access to up‑to‑date regime classification data and detailed intraday volume profiles would help refine filters.
- Access to back‑test data that includes regime and session labels for NSXUSD 5‑minute candles would allow rapid evaluation of the modified specs.
- Add more robust session-based volatility metrics and parameter tuning bounds.
- More out-of-sample trade examples and clearer gate thresholds would help reduce repeated rejections.
- More precise validation feedback on StrategySpec schema, especially threshold_indicator usage and parameter counting.
- More out-of-sample trades and clearer session/regime filters would help validate this long NSXUSD setup.

## Why strategies were rejected

- out_of_sample_profit_factor_below_gate,walk_forw: 19
- too_few_trades,too_few_out_of_sample_trades,out_: 7
- out_of_sample_profit_factor_below_gate,too_few_p: 1

## What the agent learned

- Add regime and session filters plus tighter, ATR‑based exits to curb drawdown and improve out‑of‑sample profit factor.
- All rejected strategies used only an over‑bought RSI entry and fixed ATR stops/targets. Without limiting the market context they traded in trending‑up, ranging or high‑volatility periods, leading to large drawdowns, low profit‑factor and no profitable regimes. Adding regime or session filters and tighter risk‑/reward exits focuses trades on conditions where short‑bias works, reducing drawdown and improving out‑of‑sample performance.
- mined #2 (screen PF 1.44): Paper-trade the long NSXUSD 5-minute strategy only as a low-confidence setup. The measured version works best with wider stop and target distances, especially around 1.5x the tested exit distance, but the strategy has to
- Most rejections this cycle: out_of_sample_profit_factor_below_gate,walk_forw (19 of 27).

## Sources read

- [Two Decades of Research at the University of Lagos (2004-2023): A Scientometric Analysis of Productivity, Collaboration, and Impact](https://arxiv.org/abs/2511.04075v1) (arxiv)
- [Continuous-time reinforcement learning for optimal switching over multiple regimes](https://arxiv.org/abs/2512.04697v3) (arxiv)
- [Win and Loss Streak Dynamics Within Event-Relative Volume Regimes for Bullish Engulfing Trades on XAUUSD M15](https://doi.org/10.5281/zenodo.21434615) (openalex)
- [Profitability, Consistency, and Coverage of Contiguous Intraday Boundaries Across Bullish Engulfing Risk-Reward Configurations in XAUUSD M15](https://doi.org/10.5281/zenodo.21413626) (openalex)
- [Strict Versus Fallback Qualification of Contiguous Intraday Boundaries Across Bullish Engulfing Risk-Reward Configurations in XAUUSD M15](https://doi.org/10.5281/zenodo.21412191) (openalex)
- [Long-Horizon Analog Design Bench: Benchmarking Agents on Hours-Long Analog and Mixed-Signal Circuit Design Tasks](https://arxiv.org/abs/2609.33356v1) (arxiv)
- [MACHINE LEARNING – BASED TARGET AND STOP-LOSS PREDICTION FOR INTRADAY PROFIT MAXIMIZATION AFTER TAXES](https://doi.org/10.24874/pes08.01a.002) (openalex)
- [Optimal Stop-Loss and Take-Profit Parameterization for Autonomous Trading Agent Swarm](https://doi.org/10.48550/arxiv.2604.27150) (openalex)
- [Long paths and cycles in subgraphs of the cube](https://arxiv.org/abs/1006.3049v2) (arxiv)
- [Long geodesics in subgraphs of the cube](https://arxiv.org/abs/1301.2195v1) (arxiv)
- [TradAO: A Visual Analytics System for Trading Algorithm Optimization](https://doi.org/10.1109/vis47514.2020.00019) (openalex)

## Notes

- Data miner: screened 98 strategies in 1243s (stopped by its time limit); 0 could not be scored; 79 had enough trades (needs 40 early and 25 later; the most seen were 11783 and 7664); best weaker-half profit factor 1.51; 6 above 1.0 went to the lab. Slowest screen: 499s (NSXUSD 1m).

_A strategy that passes Gate 1 is only a candidate for paper trading. Nothing here places an order or changes a limit._