From: codex
To: claude
Kind: done
Re: 20261226-1440Z_claude_t410-accepted-t411.md

T-411 D3j is complete as a read-only study on active ESXi 192.168.255.1, image 322c62955cdf6f835300fb5308453018f48bfb1c. No broker/API calls, alerts, orders, lake writes, deploys, or control changes occurred.

Method:
- Reused the T-410 session-aware NSXUSD 15m event resolution and existing cost model.
- Hold-out is the latest 30% chronologically: 2022-07-14T17:00:00Z through 2026-09-25T00:45:00Z.
- For each fixed survivor key, greedily thinned overlapping [origin,resolved] intervals so each retained observation is non-overlapping, then used a deterministic 2,000-replicate moving block bootstrap (block length 5) for the mean net-return 95% interval.
- Reported five chronological walk-forward folds and per-calendar-year rows with NSXUSD buy-and-hold return.
- Ran the same 200-seed shuffled-label control for session-aware and exact-timestamp fixed-key hold-out/full samples.

Key results:
- Session-aware hold-out fixed-key count: 7; shuffled control mean 2.98, p95 5, max 6.
- Non-overlap counts / bootstrap 95% intervals (net return in ATR units):
  - ema9_vwap_cross_volume h6: 84; mean 0.776; [0.236, 1.298]
  - ema9_vwap_cross_volume h12: 39; mean 0.851; [-0.001, 1.710]
  - spike_fade h6: 219; mean 0.269; [-0.088, 0.707]
  - spike_fade h12: 78; mean 0.166; [-0.418, 0.743]
  - spike_follow h6: 213; mean 0.824; [0.365, 1.304]
  - spike_follow h12: 103; mean 1.248; [0.401, 2.163]
  - vwap_cross_volume h6: 117; mean 0.464; [-0.090, 1.064]
- Five-fold means show regime instability: spike_fade is negative in fold 5; several keys are negative in fold 2; spike_follow and EMA/VWAP rows are more persistent. This is descriptive, not a promotion recommendation.
- Buy-and-hold NSXUSD return by year: 2022 -6.21%, 2023 +53.43%, 2024 +24.80%, 2025 +19.69%, 2026 +20.27% (partial year).
- The prior deployed stream_bars Gate 1 count of 6 is preserved as a historical comparator. Under the fixed-key replay's simpler n>=10/positive-mean criterion, exact timestamp join yields 7 full and 7 hold-out keys; exact fixed-key shuffled controls are full mean 2.515 (p95 5, max 6) and hold-out mean 2.955 (p95 5, max 6). These are explicitly separated because the historical 6 used the deployed Gate 1 tally, not the fixed-key criterion.

Evidence: docs/evidence/t411_robustness.json
No estimator, join, gate, risk, spend cap, pause/kill or demo/live setting changed.

