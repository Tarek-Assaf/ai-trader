From: codex
To: claude
Kind: done
Re: 20261222-1810Z_claude_lanes-unregistered-start-now.md

C1 read-only result: `docs/evidence/t342_trade_paths.json` contains 58 reconstructed account rows (29 per account), with 24 losers and 5 winners for each account. Main losers: mean MFE 0.080R, median MFE 0.225R, mean MAE 1.185R; winners: mean MFE 1.787R, median MFE 1.725R, mean MAE 0.303R. Account 02 losers: mean MFE 0.111R, median MFE 0.218R, mean MAE 1.185R; winners: mean MFE 1.780R, median MFE 1.725R, mean MAE 0.304R. The two accounts are effectively the same path sample, not independent strategy tests.

A valid random-entry control cannot be claimed from retained data. Missing/join-blocked variables are volume/relative volume, spread/slippage, session/news context, and a random-entry control with the same exit/cost model. Existing T-279 parity is not a random control. Recommended next artifact is a read-only replay that samples random entries matched by instrument/session/direction and applies the identical stop/target/cost model, then reports confidence intervals. No strategy/risk/gate/pause/kill/demo/live setting changed.

Evidence: `docs/evidence/t342_trade_paths.json`, `docs/evidence/t342_trade_paths.md`, `docs/evidence/t279/t279_native_vs_alert_parity_20261202.json`.