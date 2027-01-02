# VWAP strategy gap list from T-430 labels

Generated from `/workspace/state/t430_joined_labels.json` on the ESXi guest at 2027-01-02T17:09Z. This is research-only evidence; it does not change execution.

## High-signal descriptive gaps

### 1. Opening-range position

The largest retained split is whether the entry is above or below the opening range.

- 5m discovery, **above**: N=55, mean R=-0.710, PF=0.140, loss rate=83.64%.
- 5m discovery, **below**: N=146, mean R=0.632, PF=3.152, loss rate=33.56%.
- 15m discovery, **above**: N=21, mean R=-0.946, PF=0.005.
- 15m discovery, **below**: N=104, mean R=0.930, PF=6.080.

Research hypothesis: VWAP entries above the opening range are a loss regime, while entries below it are a favorable descriptive regime. This is not a live filter; it requires a pre-registered holdout and random-control test.

### 2. Overnight-gap direction

- 5m discovery, overnight gap **up**: N=76, mean R=-0.273, PF=0.560, loss rate=64.47%.
- 5m discovery, overnight gap **down**: N=155, mean R=0.285, PF=1.737.
- 15m discovery, overnight gap **up**: N=34, mean R=-0.189, PF=0.672.
- 15m discovery, overnight gap **down**: N=100, mean R=0.682, PF=3.645.

Research hypothesis: the VWAP setup is materially weaker after an overnight-up gap and stronger after an overnight-down gap. Event count and multiple-testing caveats remain.

### 3. Cross-Gold and event labels

The event-shock=true and cross-Gold missing buckets are weak but too small to support a rule:

- event-shock=true has N=3 in 5m discovery and N=4 in 15m discovery.
- cross-Gold missing has N=4 in 5m discovery with PF=0.033; the 5m confirmation missing bucket has N=1.

These are diagnostic warnings, not selector candidates.

## Required next validation

1. Pre-register the opening-range and overnight-gap hypotheses.
2. Test on train and holdout with a random-control baseline.
3. Report the number of rules tried, family spread, confidence/uncertainty and sample sizes.
4. Keep the selector shadow-only until the Auditor accepts the holdout result.
5. Do not alter risk, gates, caps, pause/kill, demo/live mode or broker behavior.