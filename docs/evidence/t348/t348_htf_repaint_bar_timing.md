# T-348 higher-timeframe repaint and bar-timing check

Read-only comparison of the retained T-279 native-versus-TradingView parity artifact against the T-336 closed-3m-bar specification. No broker/API call, alert, order, parameter or control change was made.

## Closed versus forming HTF comparison

| Market | Alerts | Closed matched ±1 | Closed exact | Forming matched ±1 | Forming exact | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| GOLD | 77 | 27 | 18 | 27 | 18 | No match-count sensitivity in this sample |
| US100 | 74 | 28 | 14 | 29 | 15 | Forming adds one ±1 and one exact match; unmatched falls 46 to 45 |

## HTF refresh evidence

The retained HA failures have refresh_ready=false at the alert bar: GOLD has 11 closed and 10 forming rows; US100 has 8 closed and 6 forming rows. This demonstrates a higher-timeframe refresh/state gap at those bars, but it does not prove that TradingView used a forming bar or identify a safe repaint fix.

## Runtime boundary

The T-336 specification is explicitly driven by closed 3-minute bars. The retained artifact does not include a validated TradingView alert-time HTF snapshot for each alert. Therefore the one-match US100 sensitivity is diagnostic only; changing HTF mode, bar timing, gates or risk from this sample would be unsafe and is not proposed here.

## Evidence

- docs/evidence/t279/t279_native_vs_alert_parity_20261202.json
- docs/specs/t336_shadow_vs_tradingview.md
- agent_state/notes/20261222-1841Z_codex_t348-b5.md
- Online main read before this report: de0ad01c185287ac77756f4dbcded3683b0c8c2c

No gate, risk, spend cap, pause/kill, live/demo setting, broker credential, deployment, alert or order changed.