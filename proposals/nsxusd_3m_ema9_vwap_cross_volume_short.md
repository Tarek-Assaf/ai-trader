# NSXUSD 3m EMA9 x VWAP cross with volume, short side

Status: research proposal only. This is not an accepted, promoted or executable strategy. Written by Claude from the
Codex verification note `20261218-1138Z_codex_t337-ema9-vwap-verify.md` and the T-337 run (evidence files stay on the
guest: `/workspace/state/discovery/t337/` and `t337_verify_ema9_vwap.json`). The owner proposed the EMA9 x VWAP idea on
2026-12-15; this is the version that survived the volume study.

## Plain-language description
On 3-minute Nasdaq bars during regular US hours, when EMA9 crosses **below** the volume-weighted VWAP and the signal bar's
volume is at least 1.5 times the usual volume for that time of day, go short on the next bar's open and hold for 36 bars
(108 minutes). Only the short side showed an edge. Volume comes from QQQ (the US100 proxy), not from Capital.com.

## Declarative specification
```yaml
instrument: NSXUSD (volume proxy: QQQ)
timeframe: 3m
direction: short
session: regular US hours (09:30-16:00 New York, DST aware)
event: ema9_vwap_cross_volume   # EMA9 crosses below VWAP (anchored at the NY open), relative volume >= 1.5
entry: next bar open
exit: time_36_bars (108 minutes); no stop in the study
cost_scenarios_points: [4.0, 6.0]
selection_years: [2020, 2021, 2022, 2023]
holdout_years: [2024, 2025]
```

## Evidence (after costs, ATR units)
| Check | Result |
|---|---|
| Runner screen (overlapping events), 3m, cost 4, 36 bars | 344 selection events, +1.55 ATR, z 7.05, 4/4 years; holdout 171 events +1.17 ATR |
| Non-overlapping events, 3m, cost 4 | n=462, mean +1.399 ATR, block-by-day z 4.07, 6/6 years positive, holdout about +1.208 ATR |
| Non-overlapping, 3m, cost 6 | mean +1.281 ATR, holdout about +1.108 ATR |
| Non-overlapping, 5m, cost 4 | n=292, mean +1.500 ATR, z 4.64, 6/6 years, holdout about +1.156 ATR |
| Non-overlapping, 5m, cost 6 | mean +1.417 ATR, holdout about +1.086 ATR |
| Controls on the holdout (same volume without the cross; unconditional short) | about -0.22 to -0.37 ATR, so the profit is tied to the cross, not to a falling market |
| Alignment HistData vs Alpaca | best lag 0, minute-return correlation 0.392; lags -2..+2 near zero |
| Maximum drawdown of the non-overlapping path | 48.9 ATR (3m), 36.5 ATR (5m) |

## What was not tested / reasons for caution
1. **No stop in the study.** The exit is time only. A path with a 49 ATR drawdown cannot be traded as is; a stop and the
   Capital.com minimum-stop rules must be tested before any execution (the T-325 exit study found no stop variant yet).
2. Volume is a QQQ proxy, and the instrument traded on Capital.com is the CFD index, with its own spread and slippage.
3. Short side only; the same definition on the long side has no edge, which is plausible for a screen but unproven.
4. Parameters (relative volume 1.5, 36 bars, EMA9) were chosen on 2020-2023, and the holdout was read once.
5. Entry at the next bar open is assumed; live entry latency (about 3 s today) is small against 3-minute bars but not tested.

## Next steps (no order is placed by any of them)
1. T-336 shadow book: add this rule as a second candidate, shadow only, and compare daily with TradingView alerts.
2. Exit study on this rule: fixed ATR stops, time exits, flip exit; report drawdown and the Capital.com minimum stop.
3. Owner decision after at least 30 shadow trades: Accept (starts the normal build, test and Gate 1 path; never an order) or Refuse.

## T-328 exit-study follow-up

The corrected read-only 2020--2025 exit comparison is recorded in
`docs/evidence/t328_ema9_vwap_exit_study.md` and on the ESXi guest at
`/workspace/state/discovery/t328_ema9_vwap_exit.json`. The study used 628
volume-qualified short signals, 2020--2023 selection and 2024--2025 holdout,
with 4- and 6-point costs. A 108-minute time exit was positive in both splits
(+12.24/+13.59 points at cost 4; +10.24/+11.59 at cost 6). After correcting
the initial survivorship bug, flip and fixed 1x/1.5x/2x ATR exits also count
all 382/182 events and are positive in both splits. These are research results
only; no stop/exit is accepted, and the proposal remains blocked from any
order path pending owner decision and the shadow-run acceptance criteria.

## Verdict
Passes the study rules and the four verification checks; not ready for any live or demo order because it has no stop and
no shadow evidence yet.
