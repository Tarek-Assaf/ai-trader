# T-430 Spec: VWAP loss root-cause study (proper test)

Owner, 1 Jan 2027 19:49 Riyadh: "I want a proper test, I want to know what triggered the loss, and what variables were the root cause of the loss."
Strategy: `ema9_vwap_cross_volume` short, NSXUSD. Timeframes: 15m (main) and 5m. Exits: baseline stop 1.5 ATR, plus close-confirmation variant. Research only.

## 1. Question
For every losing trade: (a) what happened (loss type), (b) which measurable conditions, known BEFORE entry, raise the chance of that loss, (c) how large and how reliable each effect is on data the study did not use to find it.
Note: historical data shows association, not proven cause. "Root cause" here means a pre-entry variable whose effect is large, stable across years, confirmed on unseen data, and has a plausible market mechanism. Anything weaker is reported as a lead, not a cause.

## 2. Loss types (label every losing trade, rule-based, thresholds fixed before looking at results)
- `fast_reversal`: adverse move >= 0.8 ATR within the first 3 bars.
- `event_shock`: a scheduled release or headline inside the trade or within 30 minutes before entry, with a bar range >= 2x median.
- `trend_day`: session return from open to entry > +0.5% and price above the 20-day average (short against an up-trend day).
- `slow_grind`: stop hit after more than 12 bars without MFE >= 0.5 R.
- `late_session`: entry in the last hour.
- `other`.
Report counts and total R per type, per timeframe, per year.

## 3. Candidate variables (pre-entry only; each with its exact definition in the evidence)
Time: month, weekday, hour NY, minutes since open, days to month end, holiday-adjacent day.
Price context: distance to prior-day high/low, overnight high/low, opening-range high/low (ATR units); move into the cross (ATR and bars since session high); gap from prior close; prior-day range vs 20-day median; trend vs 20/50/200-day; session return to entry.
Signal bar: body/wick ratio, close location in bar range, bar range vs ATR, relative volume, VWAP and EMA9 distance, VWAP slope.
Volatility/regime: ATR vs 60-day median, VIX level and intraday change, VIX regime bucket.
Events/news: minutes to/from the nearest FRED scheduled release (Q-102 = A); release type; headline count within 30/60 minutes where data exists (state coverage per year; Finnhub covers 2026 only, Marketaux blocked: report as missing, never impute).
Cross-asset (where data exists, else marked missing): SPY, TLT or 10-year yield (FRED daily), UUP or dollar proxy, QQQ vs NSXUSD divergence, moves in the prior 15 and 60 minutes.
Sequence: previous trade result, current loss streak, trades already taken that day.

## 4. Method
1. Data split: discovery 2020-2023; confirmation 2024-2025 used once at the end. Also rolling walk-forward (2 train years -> next test year, 2022-2025).
2. Univariate: loss rate, mean R and fast-reversal rate per bucket (quintiles or categories) with 95% intervals; Fisher/Mann-Whitney tests; Benjamini-Hochberg and Holm corrections over all variable x bucket tests; report the count of tests.
3. Multivariate on discovery only: regularised logistic regression (target: loss, and separately fast_reversal) and a shallow decision tree (depth <= 3, min 20 trades per leaf); permutation importance; stability via 200 bootstrap resamples (share of resamples in which each variable is selected).
4. Confirmation: apply the top variables and any derived rule unchanged to 2024-2025 and to each walk-forward test year. A variable is a confirmed root cause only if: corrected p < 0.05 on discovery, same direction in >= 4 of 5 yearly test folds, effect holds on 2024-2025, and selected in >= 70% of bootstraps.
5. Placebo checks: shuffle trade labels (1,000 permutations) to show the importance ranking is not reproduced by noise; matched random entries (same hour/session) to show the variable affects strategy losses specifically, not the market in general.
6. Seasonality (owner question 19:44): month and quarter effects tested the same way; a month filter counts as a variant in the correction.
7. Actionability: for each confirmed variable, the rule it implies (skip, reduce size, require confirmation, early exit), its effect on the confirmation period (trades kept, win rate, mean R, PF, max DD) and what it removes (losers vs winners).
8. Post-entry early-exit study (first 1-3 bars), reported separately as an exit rule, not a root cause.

## 5. Deliverables
- `docs/evidence/t430_trades.csv`: every trade with all variables, loss type and R.
- `docs/evidence/t430_root_cause.json` and `.md`: loss-type table; univariate tables; model coefficients/importance with bootstrap stability; placebo results; confirmation results; seasonality; actionable rules.
- Owner summary in plain words: "Losses are mainly triggered by ...", "Confirmed root-cause variables: ... (effect, confidence)", "Leads that did not confirm: ...", "Rules that help on unseen data: ...".
- Auditor checklist filled: no look-ahead (every variable timestamped <= entry), no holdout use during discovery, test count, costs included.

## 6. Limits
No bid/ask or order-flow tape; news coverage is partial; all results are research-only and go to the Auditor, gates and owner before any shadow or trading use. No broker, order, gate, risk, cap, pause/kill or live/demo change.
