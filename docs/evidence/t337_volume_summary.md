# T-337 volume study (research only)

## Verdict

**Status: unverified screen result.** UTC alignment of the two sources, session-matched controls and the unconditional-short comparison have not been checked. Nothing here is to be enabled or proposed for trading.

The volume-conditioned study produced runner-screen survivors for NSXUSD (QQQ proxy for Capital.com US100) at both 3-minute and 5-minute resolutions. The runner's stored screen used a 3/4-positive-years threshold; the spec requires 4/4. After applying the spec rule, the qualifying counts are **1/1 at 3m** and **3/1 at 5m** (4-point / 6-point costs). XAUUSD (GLD proxy for Capital.com Gold) had ample events but no qualifying row: **no edge found**, not “not testable.” The retained result artifact does not expose the required UTC join coverage by year, largest gap, hit rate, plain-event comparison, or R², so those fields are reported as unavailable rather than inferred.

This is a read-only research result. It did not change gates, risk, spend caps, pause/kill settings, broker controls, or deployment. No broker calls or orders were made. The inputs are Alpaca ETF proxies joined to the HistData price lake; they are not Capital.com prices.

## Run-level data

| Proxy | Resolution | Cost cases | Joined bars | Candidate rows | Survivors (4-point / 6-point) |
|---|---:|---|---:|---:|---:|
| NSXUSD (QQQ → US100) | 3m | 4 / 6 | 1,695,990 | 48 each | screen 6 / 3; spec 1 / 1 |
| NSXUSD (QQQ → US100) | 5m | 4 / 6 | 991,429 | 48 each | screen 9 / 6; spec 3 / 1 |
| XAUUSD (GLD → Gold) | 3m | 1.6 / 2.4 | 2,026,317 | 48 each | screen 0 / 0; spec 0 / 0 |
| XAUUSD (GLD → Gold) | 5m | 1.6 / 2.4 | 1,205,992 | 48 each | screen 0 / 0; spec 0 / 0 |

The study uses 2020–2023 selection and a sealed 2024–2025 holdout. The stored `survives` rows are **runner-screen survivors** (at least 40 events, positive mean, and 3/4 positive years because the deployed runner has `MIN_POSITIVE_YEARS = 3`). The spec-qualified subset is the rows with 4/4 positive years. `selection_mean_atr` and `holdout_mean_atr` are ATR units after the actual listed cost; `z` is the stored random-bar z score. The runner pools its control bars over all sessions (`evaluate()` ignores `_sess`), so it is **not** a same-session z score and must not be quoted as one until the runner is fixed and rerun. Gold costs are 1.6/2.4 points, not 4/6.

## Runner-screen survivors in the retained artifact

The table below intentionally includes the stored 3/4 screen rows so the runner output is auditable. Only rows marked **4/4** are spec-qualified survivors; 3/4 rows are screen-only and must not be promoted.

| Proxy | TF | Cost | Definition / side | Horizon (bars / min) | Selection events | Mean ATR | z | Positive years | Holdout events | Holdout mean ATR |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| NSXUSD | 3m | 4 | ema9_vwap_cross_volume / short | 12 / 36 | 373 | 0.2785 | 4.5224 | 3/4 | 180 | 0.4889 |
| NSXUSD | 3m | 4 | ema9_vwap_cross_volume / short | 36 / 108 | 344 | 1.5501 | 7.0493 | 4/4 | 171 | 1.1699 |
| NSXUSD | 3m | 4 | spike_fade / short | 12 / 36 | 7982 | 0.0156 | 12.3427 | 3/4 | 3998 | 0.0156 |
| NSXUSD | 3m | 4 | spike_follow / short | 12 / 36 | 8208 | 0.0308 | 13.0196 | 3/4 | 4077 | 0.2017 |
| NSXUSD | 3m | 4 | spike_follow / short | 36 / 108 | 6891 | 0.3702 | 12.6872 | 3/4 | 3492 | 0.8500 |
| NSXUSD | 3m | 4 | vwap_cross_volume / short | 36 / 108 | 850 | 0.4808 | 5.0767 | 3/4 | 408 | 0.4896 |
| NSXUSD | 3m | 6 | ema9_vwap_cross_volume / short | 12 / 36 | 373 | 0.1543 | 4.7333 | 3/4 | 180 | 0.3897 |
| NSXUSD | 3m | 6 | ema9_vwap_cross_volume / short | 36 / 108 | 344 | 1.4256 | 7.1416 | 4/4 | 171 | 1.0705 |
| NSXUSD | 3m | 6 | vwap_cross_volume / short | 36 / 108 | 850 | 0.3550 | 5.2219 | 3/4 | 408 | 0.3872 |
| NSXUSD | 5m | 4 | ema9_vwap_cross_volume / short | 6 / 30 | 281 | 0.2204 | 4.2824 | 3/4 | 144 | 0.5643 |
| NSXUSD | 5m | 4 | ema9_vwap_cross_volume / short | 12 / 60 | 268 | 0.8574 | 6.5717 | 3/4 | 143 | 1.1433 |
| NSXUSD | 5m | 4 | ema9_vwap_cross_volume / short | 36 / 180 | 216 | 1.5039 | 5.3911 | 4/4 | 114 | 0.8853 |
| NSXUSD | 5m | 4 | spike_fade / short | 12 / 60 | 3912 | 0.2856 | 12.6641 | 3/4 | 1994 | 0.3302 |
| NSXUSD | 5m | 4 | spike_fade / short | 36 / 180 | 2521 | 0.4599 | 8.0058 | 3/4 | 1316 | 0.2222 |
| NSXUSD | 5m | 4 | spike_follow / short | 12 / 60 | 4207 | 0.3612 | 14.8390 | 4/4 | 2149 | 0.6610 |
| NSXUSD | 5m | 4 | spike_follow / short | 36 / 180 | 2723 | 0.6528 | 10.3195 | 4/4 | 1417 | 0.7033 |
| NSXUSD | 5m | 4 | vwap_cross_thin / long | 12 / 60 | 1620 | 0.1437 | 4.5194 | 3/4 | 840 | 0.0340 |
| NSXUSD | 5m | 4 | vwap_cross_volume / short | 12 / 60 | 624 | 0.4616 | 6.5873 | 3/4 | 294 | 0.7545 |
| NSXUSD | 5m | 6 | ema9_vwap_cross_volume / short | 12 / 60 | 268 | 0.7684 | 6.7238 | 3/4 | 143 | 1.0692 |
| NSXUSD | 5m | 6 | ema9_vwap_cross_volume / short | 36 / 180 | 216 | 1.4155 | 5.4486 | 4/4 | 114 | 0.8169 |
| NSXUSD | 5m | 6 | spike_fade / short | 12 / 60 | 3912 | 0.1960 | 13.2616 | 3/4 | 1994 | 0.2590 |
| NSXUSD | 5m | 6 | spike_fade / short | 36 / 180 | 2521 | 0.3759 | 8.2535 | 3/4 | 1316 | 0.1544 |
| NSXUSD | 5m | 6 | spike_follow / short | 12 / 60 | 4207 | 0.2726 | 15.4763 | 3/4 | 2149 | 0.5916 |
| NSXUSD | 5m | 6 | spike_follow / short | 36 / 180 | 2723 | 0.5692 | 10.5799 | 3/4 | 1417 | 0.6380 |

## Required fields not present in the retained output

- UTC join coverage and largest gap by instrument/year: **unavailable**; the artifact stores only total joined-bar counts.
- Regular-hours vs extended-session split: **unavailable**.
- Hit rate, event-without-volume comparison, and next-move R²: **unavailable**.
- XAUUSD: **no edge found** (events were present, but 0/48 rows survived at each actual cost/resolution), not “not testable.”

These are evidence gaps in the runner output, not assumptions about the market. No deployment or setting change is justified by this report.
