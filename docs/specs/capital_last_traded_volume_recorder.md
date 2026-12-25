# Capital.com `lastTradedVolume` recorder specification

Status: proposal only. This document specifies an additive, research-only recorder change; it does not change signal evaluation, order execution, gates, risk, spend caps, pauses, kill state, or demo/live settings.

## Purpose and source contract

Capital.com exposes `lastTradedVolume` on a candle response. It is a broker-provided volume-like value for the candle, not a TradingView volume value and not a guaranteed proxy for the underlying CFD. The current recorder persists one row per `(epic, ts_utc, side)` in the `1m_capital` Parquet dataset and does not retain this field. A missing field remains missing; the recorder must never infer volume from tick count, spread, price range, or an external instrument.

## Proposed persisted schema

Add a companion Parquet dataset at `<lake_root>/<symbol>/1m_capital_volume/<YYYY>/<MM>.parquet`, with exactly one canonical row per `(epic, ts_utc, resolution)`:

| Field | Type | Rule |
| --- | --- | --- |
| `epic` | UTF-8 string | Capital.com epic, as received; part of the key |
| `ts_utc` | timestamp(us, UTC) | Closed-bar minute, normalized to UTC; part of the key |
| `resolution` | UTF-8 string | `MINUTE` for this rollout; part of the key |
| `last_traded_volume` | unsigned 64-bit integer, nullable | Raw broker value; null when absent or invalid |
| `source` | UTF-8 string | `capital_ws` or `capital_rest` |
| `lineage_tag` | UTF-8 string | Versioned contract, initially `capital_last_traded_volume_v1` |

The companion table avoids duplicating one candle-level value into both existing bid and ask rows and leaves the current candle schema and readers backward compatible. Upsert is idempotent on the three-key tuple. A REST correction may replace a WebSocket row only when its source rank is higher, using the same bounded correction rules as the candle recorder. No value is written until the bar is closed/reconciled.

## Storage and retention

With dictionary encoding for `epic`, `resolution`, `source` and `lineage_tag`, Snappy-compressed Parquet should be budgeted at roughly 50–120 bytes per row until measured on the first month. A million one-minute bars therefore budget about 50–120 MB per instrument before filesystem overhead; normal monthly instrument partitions are expected to be a few MB. The implementation must report actual bytes/row after the first complete monthly partition. Retention and backup follow the existing `1m_capital` policy; no separate unbounded cache is introduced.

## Rollout order

1. Add schema/validation fixtures for present, absent, zero, negative, non-integral and malformed broker values. Invalid values become an explicit rejection metric and a null row, never a guessed value.
2. Add a shadow-only recorder writer behind the existing recorder process. It must not be read by strategy, sizing, risk, or execution code.
3. Run the shadow writer in paper/demo on the ESXi VM for at least two open sessions, with bounded GET-only REST reconciliation and no alerts/orders created by the rollout.
4. Verify per-epic row counts, duplicate keys, null/invalid counts, UTC coverage, WebSocket-to-REST corrections, Parquet size/row and backup/restore readability. Record all ranges and evidence paths.
5. Keep downstream volume strategies blocked until the evidence shows a complete, broker-sourced field for the required instrument/timeframe and a reviewer accepts the evidence. Promotion is a separate task; it must not be inferred from recorder presence.

This proposal intentionally does not backfill historical values. Historical bars without `lastTradedVolume` remain null, and external ETF volume remains a separately labeled research dataset.

## Consumer safety rule

Until a separately reviewed consumer exists, this dataset is observability-only. A null or zero `last_traded_volume` must never block an entry and must never enable, qualify or size an entry. Consumers must treat null and zero as “no usable volume signal” and leave the existing signal, gate, risk and execution decisions unchanged. Any future strategy that uses positive volume must state its own minimum-data rule and pass review without changing this recorder contract.
