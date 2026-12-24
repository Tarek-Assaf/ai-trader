# T-347 T-336 daily-card mismatches (19–22 December)

Read-only evidence report for the requested UTC date buckets. The retained shadow files were read on the ESXi guest during the original B3 check on 2026-12-22; a recheck on 2026-12-24T03:06Z found the runtime files no longer present, so no new rows are inferred.

## Date-bucketed shadow rows

| UTC date | Market | Rows | Outcomes | Total P&L (file total_pnl) |
|---|---|---:|---|---:|
| 2026-12-19 | GOLD | 0 | — | 0 |
| 2026-12-19 | US100 | 0 | — | 0 |
| 2026-12-20 | GOLD | 0 | — | 0 |
| 2026-12-20 | US100 | 2 | both stop; 23:24 -28.142, 23:27 -29.939 | -58.081 |
| 2026-12-21 | GOLD | 2 | both stop; 05:03 -3.895, 23:33 -3.060 | -6.955 |
| 2026-12-21 | US100 | 5 | 02:30 TP1/TP2/TP3 +65.824; 12:30 TP1/BE +8.060; 13:36 stop -34.425; 22:09 stop -9.266; 23:27 stop -7.231 | +22.962 |
| 2026-12-22 | GOLD | 1 | stop at 15:00 | -9.362 |
| 2026-12-22 | US100 | 1 | stop at 01:48 | -34.339 |

Window totals: GOLD 3 rows / -16.317; US100 8 rows / -69.458; combined 11 rows / -85.775.

## Why the daily cards did not match

The cards retained on the VM were aggregate/current cards rather than date-bucketed cards:

| Card | matched | alert-only | shadow-only | data gaps |
|---|---:|---:|---:|---:|
| GOLD | 0 | 0 | 2 | 0 |
| US100 | 0 | 0 | 3 | 0 |

The raw T-336 rows contained native shadow signals but no joined TradingView alert rows for this window. Therefore every listed row is classified as shadow-only: no corresponding alert record in the supplied T-336 alert book. This is an evidence-retention/join gap, not proof that the native signal should have matched TradingView. Because the alert-side rows were absent, ADX/VWAP/HTF/chain/Guardian causes cannot be distinguished for these daily-card rows.

## Evidence boundary

- Spec: docs/specs/t336_shadow_vs_tradingview.md
- Read-only source files on ESXi at the original check: /workspace/state/t336_shadow/GOLD.jsonl, US100.jsonl, GOLD_daily.md, US100_daily.md
- Prior evidence note: agent_state/notes/20261222-1841Z_codex_t347-b3.md
- Recheck: ESXi 192.168.255.1, 2026-12-24T03:06Z; those four runtime files were absent, so no additional data was used.

No broker/API call, alert, order, parameter, gate, risk, spend, pause/kill, live/demo setting or credential changed. Any tuning still requires a separate T-328 proposal and owner acceptance.