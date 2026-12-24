# T-349 losers, winners and random-entry control

Read-only comparison of the retained reconstructed trade paths. No replay, broker/API call, alert, order, parameter, gate, risk, spend, pause/kill or live/demo change was made.

## Retained sample

| Account | Rows | Losers | Winners | Realized P&L |
|---|---:|---:|---:|---:|
| Account 01 | 29 | 24 | 5 | -223.59 |
| Account 02 | 29 | 24 | 5 | (same reconstructed path sample) |

Losers in Account 01 have mean MFE 0.080R, median MFE 0.225R and mean MAE 1.185R. Winners have mean MFE 1.787R, median MFE 1.725R and mean MAE 0.303R. Account 02 is effectively the same path sample: losers mean MFE 0.111R / median 0.218R / mean MAE 1.185R; winners mean MFE 1.780R / median 1.725R / mean MAE 0.304R.

## Random-entry control status

A valid random-entry control cannot be claimed from the retained artifacts. The required joined variables are missing or incomplete: volume/relative volume, spread/slippage and session/news context, plus a random control using the identical entry, stop, TP/BE ladder, cost and close model. T-279 parity is not a random control.

The safe next experiment is a read-only replay that samples random eligible market-open timestamps matched by instrument, session and direction, excludes observed alert/entry timestamps, uses a fixed recorded seed, applies the identical exit/cost model, and reports per-trade MFE/MAE/P&L plus bootstrap confidence intervals for strategy-minus-control. Blocked/refused alerts remain separate from executed-trade P&L. No replay was run because the retained inputs cannot guarantee that equivalence.

## Evidence

- docs/evidence/t342_trade_paths.json
- docs/evidence/t342_trade_paths.md
- docs/evidence/t279/t279_native_vs_alert_parity_20261202.json
- docs/specs/t331_loss_autopsy.md
- docs/specs/t342_offline_trade_path_reconstruction.md
- agent_state/notes/20261222-1849Z_codex_lane-c1-winners-losers-random-control.md
- agent_state/notes/20261222-1946Z_codex_lane-c1b-random-entry-control.md

Conclusion: the loss/winner path statistics are descriptive only; a valid random baseline is still blocked by missing retained fields. No settings were changed.