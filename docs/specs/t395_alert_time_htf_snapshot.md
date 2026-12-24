# T-395: retain the TradingView alert-time HTF snapshot

Status: specification only; additive observability, no execution change.

## Purpose

T-348 showed a closed-versus-forming HTF parity difference, but retained alert rows do not identify the exact HTF state that TradingView exposed at alert time. This spec defines a stable, per-alert snapshot so future parity and loss studies can distinguish a bar-timing/repaint observation from an execution or strategy change.

This document does not select a new HTF mode, change bar timing, or change any gate, risk, spend cap, pause/kill state, broker setting, or live/demo setting.

## Snapshot contract

At the instant a TradingView alert is accepted into the journal (before reconstruction or broker preflight), carry an optional `htf_snapshot` object. Values are facts available at that instant; unavailable values remain `null` with an optional reason. Never backfill a current value into an old alert.

Required fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `timeframe` | string | HTF resolution used by the parity path. |
| `bar_open_time` | RFC3339 timestamp/null | Open time of the HTF bar that supplied the values. |
| `bar_closed` | boolean/null | Whether that HTF bar was closed when the alert was recorded. |
| `bar_state` | enum/null | `closed`, `forming`, or `unknown`. |
| `ha_open`, `ha_close` | decimal/null | Heikin-Ashi values for the selected HTF bar. |
| `ema_value` | decimal/null | EMA value and `ema_period` used by the parity path. |
| `refresh_ready` | boolean/null | Whether the HTF refresh/state was ready at alert time. |
| `source` | enum | `alert_payload`, `shadow_reconstruction`, or `unavailable`. |
| `captured_at` | RFC3339 timestamp | Capture time, distinct from alert time. |
| `missing_fields` | array[string] | Field names unavailable at capture time. |

If the parity path has separate HA/EMA timeframes, use one object per timeframe under `timeframes`; otherwise the single object above is sufficient. Do not infer `bar_closed` from a later candle or broker fill.

## Storage and join

1. **Alert journal/audit row (primary):** store the object under an additive `htf_snapshot` column/key on the existing TradingView alert record. The existing alert correlation id/cycle id remains the join key.
2. **Shadow row (copy):** copy the exact object to the per-alert shadow/reconstruction row used by T-336/T-342, keyed by the same `cycle_id` and alert id.
3. **Trade retention entry snapshot (optional copy):** when an alert becomes an executed or refused reconstruction, copy it into existing `entry_snapshot.htf_snapshot`. This is observability only; it must not be read by sizing, Guardian, gates, or order submission.
4. **Evidence exports:** read-only evidence files may serialize the same object under `htf_snapshot`. Preserve `null` and `missing_fields`; never manufacture values.

Use the existing alert id/cycle id and account-independent alert record so both accounts share the same HTF facts. Account-specific fills remain separate.

## Retention and compatibility

- Additive migration only; old rows remain valid with a missing/null snapshot.
- JSON serialization is deterministic and secret-free.
- Missing snapshot is an evidence gap, not a reason to reject an alert or pause execution.
- No production code may use this field for a gate, risk calculation, stop/target calculation, or broker request.

## Acceptance checks

- Unit fixtures cover closed, forming and unavailable snapshots and preserve null/missing fields.
- Alert journal and shadow row round-trip the same snapshot and join by cycle id/alert id.
- Existing execution tests remain unchanged; no alert or order is generated for validation.
- No HTF mode, bar timing, gate, risk, spend cap, pause/kill, credential or live/demo setting changes.
