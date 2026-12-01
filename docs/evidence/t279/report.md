# T-279 native-versus-alert parity (T-298 rerun)

Generated `2026-12-02` from the ESXi VM, using the merged
`scripts/t279_native_vs_alert_parity.py` (T-297). The run was read-only: it
read both account databases and the recorded Capital.com minute-bar lake; it
did not call the broker and did not write alerts, orders, controls, risk, or
runtime state.

## Run and raw artifact

- Comparison start: `2026-11-03T16:19:00Z`.
- Raw/full artifact: `t279_native_vs_alert_parity_20261202.json`. Its
  per-mode `matches` and `unmatched` arrays are the raw alert rows, including
  account labels, timestamps, direction, signal bar, first failing gate and
  gate inputs. It also contains every native signal without a matching alert.
- Distinct alerts: **151**; merged alert rows: **196**.
- Alert rows by recorded database label: `database-1` **148** and
  `database-2` **48** (rows can be shared by both accounts).
- Warm-up is bounded to three days: replay input begins
  `2026-10-31T16:19:00Z` for the `2026-11-03T16:19:00Z` comparison start.

## Results (signal bar and ±1 three-minute bar)

| Market | HTF mode | Native signals | Alert rows | Matched ±1 bar | Matched on signal bar | Unmatched | Native without alert | Largest first-failing gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| GOLD | closed | 68 | 77 | 27 | 18 | 50 | 41 | `adx` (17) |
| GOLD | forming | 68 | 77 | 27 | 18 | 50 | 41 | `adx` (17) |
| US100 | closed | 82 | 74 | 28 | 14 | 46 | 54 | `adx` (13) |
| US100 | forming | 81 | 74 | 29 | 15 | 45 | 52 | `adx` (13) |

Best diagnostic mode is `US100:forming` by one match (29 versus 28). GOLD is a
tie (27 each). This is diagnostic evidence only; the runtime is configured to
use TradingView as its external entry authority, so the native replay must not
replace or manufacture alerts.

## Mismatch causes and proposed fix

The dominant first failing gate in both markets and both modes is `adx`, with
`vwap_distance` and `ha_cross` next. The complete per-mode counts and gate
inputs are in the JSON artifact. The proposed fix is **not applied**: do not
loosen gates or alter prices/risk based on this comparator. The actionable
follow-up is to investigate why TradingView alerts and the native diagnostic
port differ, while preserving the external-alert authority.

## Pine notes

The artifact records the strategy semantics that affect parity: TP is tested
before SL on the same bar (optimistic); a BE exit after TP1/TP2 is booked at
`+1R`/`+2R`; and `request.security(..., lookahead_off)` shows a forming HTF bar
live but only the finished bar in history, so live signals can repaint versus
history.

## Conclusion

T-297's corrected matching and gate-direction logic produces a usable,
read-only comparison. It does not prove that the strategy should be changed:
the largest difference is `adx`, and the external TradingView signal remains
the entry authority. No broker or trading state was changed by this run.
