# T-430 Auditor scorecard (descriptive, shadow-only)

Generated from the accepted T-430 label join on the ESXi guest at 2027-01-02T17:09Z.

## Evidence

- Source: `/workspace/state/t430_joined_labels.json`
- Rows: 664
- Frames: 5m discovery (285), 5m confirmation (146), 15m discovery (163), 15m confirmation (70)
- No broker, order, risk, gate, cap, pause/kill, live/demo or deployment setting was changed.
- This is a descriptive scorecard, not a promotion decision.

## Scorecard

| Check | Result | Evidence / caveat |
|---|---|---|
| Discovery and confirmation separated | PASS | Four retained frame summaries are present. |
| Sample sizes reported | PASS | Frame counts and bucket counts are retained. |
| Loss rate and profit factor reported | PASS | Overall and bucket-level values are present. |
| Pre-entry/event joins | OBSERVED | T-430 joined-label output is the source; an independent re-run was not performed in this check. |
| Out-of-sample validation | CONDITIONAL | The accepted OOS opening-filter artifact is separate; these joined labels are not by themselves an OOS claim. |
| Multiple-testing adjustment | NOT PROVIDED | Do not treat the best bucket as a validated edge. |
| Missing-data handling | PASS WITH CAVEAT | Missing buckets are retained; tiny missing buckets are not decision evidence. |
| Promotion to execution | NO-GO | Research/shadow only; no rule or selector is promoted. |

## Overall retained results

| Frame | N | Loss rate | Mean R | Profit factor |
|---|---:|---:|---:|---:|
| 5m discovery | 285 | 49.12% | 0.159 | 1.351 |
| 5m confirmation | 146 | 49.32% | 0.363 | 1.916 |
| 15m discovery | 163 | 45.40% | 0.396 | 2.140 |
| 15m confirmation | 70 | 42.86% | 0.781 | 3.167 |

## Auditor verdict

**Descriptive PASS / promotion NO-GO.** The retained study is internally useful for gap discovery, but the sample is segmented, multiple-testing correction is absent, and the strongest buckets need a pre-registered holdout/random-control test before any selector or strategy change.