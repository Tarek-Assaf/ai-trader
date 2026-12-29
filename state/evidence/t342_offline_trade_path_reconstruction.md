# T-342 offline trade-path reconstruction

Read-only derived evidence; no causality is claimed.

| Account | Trades | Winners | Losers | Missing bars | Realized P&L |
|---|---:|---:|---:|---:|---:|
| Account 01 | 29 | 5 | 24 | 0 | -223.59 |
| Account 02 | 29 | 5 | 24 | 0 | -202.75 |

Trades with missing timestamps or paths: 0

## Winner versus loser path summary

Values are mean / median; times are seconds from entry. Null means no value was available.

| Account | Outcome | Count | MFE points | MAE points | MFE R | MAE R | First adverse (s) | First favourable (s) | Missing-bar deals |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Account 01 | winners | 5 | 10.68 / 10.16 | 1.80 / 2.33 | 1.79 / 1.72 | 0.30 / 0.40 | 53.40 / 53.72 | 53.40 / 53.72 | none |
| Account 01 | losers | 24 | 8.83 / 3.80 | 33.80 / 31.85 | 0.08 / 0.23 | 1.19 / 1.17 | 315.37 / 53.29 | 61.40 / 52.25 | none |
| Account 02 | winners | 5 | 10.67 / 10.16 | 1.81 / 2.33 | 1.78 / 1.72 | 0.30 / 0.40 | 53.23 / 53.34 | 53.23 / 53.34 | none |
| Account 02 | losers | 24 | 8.80 / 3.81 | 30.85 / 31.80 | 0.11 / 0.22 | 1.18 / 1.16 | 312.93 / 53.17 | 61.35 / 52.68 | none |

Per-trade details are in the JSON artifact.
