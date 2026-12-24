# T-396: retained market-context fields for the random-entry control

Status: specification only. This is an additive observability contract; it does not change execution, sizing, gates, risk, spend, pause/kill, broker settings, or live/demo mode.

## Purpose

T-349 showed that the retained reconstruction is descriptive but cannot support a valid random-entry baseline. The missing comparison variables are volume/relative volume, spread/slippage, session and news context, plus the exact entry/exit/cost inputs that a random control must reuse. This spec defines where those facts are captured and how they join to the existing T-342 trade-path rows. Missing values remain null with a reason; they are never backfilled from a later bar.

## Join and storage contract

Use the existing account-independent alert correlation wherever possible:

- cycle_id is the primary join key; alert_id is the TradingView alert id when present.
- Account-specific fills join with (cycle_id, account_id, deal_id). The same alert facts must be copied to both account rows without mixing fills or P&L.
- At alert acceptance, add an observational market_context object to the existing alert journal/audit payload and to the retained entry context. The existing entry_snapshot JSON column is the compatible persistence surface; no new trading-table column is required for this spec.
- The T-342 derived row should expose market_context (or its stable subkeys) while retaining the original entry_snapshot, plan, candle_path and lifecycle. The offline script must read this data only and must not write to trade_retention, audit_log or any execution table.
- Capture values once at alert/entry time with captured_at, source, timeframe and missing_fields. Do not recompute a current value during close processing.

Suggested shape:

~~~json
{
  "captured_at": "RFC3339",
  "source": "alert_payload|broker_quote|recorder|calendar|unavailable",
  "timeframe": "3m",
  "volume": {},
  "spread_slippage": {},
  "session": {},
  "news": {},
  "indicator_state": {},
  "exit_cost_model": {},
  "missing_fields": []
}
~~~

Each section is optional and must be JSON-safe. A section with unavailable data is retained as { "value": null, "reason": "..." } rather than omitted silently.

## Fields captured at the alert/entry

### Volume and relative volume

Record the bar/timeframe and provenance, not just a scalar:

- volume: numeric value or null
- relative_volume: volume divided by the configured lookback mean/median, or null
- lookback_period, baseline_kind (mean/median), sample_count
- bar_open_time, bar_closed, is_partial
- provider/source, captured_at, and missing_reason when the feed does not expose volume

The random control must use the same instrument, timeframe, bar-closed rule, lookback and missing-volume policy. It must not substitute a later bar or a different provider.

### Spread and slippage

Capture the quote used at acceptance and the entry price model:

- bid, ask, mid, spread_points, point_value and quote timestamp
- reference_price from the alert/reconstruction, accepted_entry sent to the broker, and signed slippage_points (accepted_entry - reference_price, direction-aware)
- quote_source, price_precision, tick_size, and whether the quote was stale
- missing_reason when bid/ask or a trustworthy quote is unavailable

The random control must enter with the same next-bar/quote rule and the same direction-aware spread/slippage treatment. It may not use the TradingView close as a fill when the live path uses a broker quote.

### Session and market state

Record the schedule decision that existed at alert time:

- timezone, session_label (for example Asia/London/New York or the configured broker session)
- market_open, expected_open, in_break, holiday, and minutes_from_session_open
- instrument/epic and broker calendar source/version
- bar_open_time, alert_received_at, and market_status_source

The random control must sample only the same eligible market-open state and preserve scheduled breaks/holidays as non-tradeable. A missing session value is a data gap, not permission to infer one.

### News context

This is context only; it is not a new gate:

- provider, event_id, event_time, currency_or_asset, impact
- seconds_to_event, seconds_since_event, is_high_impact_window
- retrieved_at, provider response/status, and missing_reason

No credentials or full news payloads are retained. If no provider is configured or the lookup is unavailable, store null and the reason. The random control must use the same provider, lookback window and missing-news policy for both strategy and control; it must not silently exclude only losing trades.

### Indicator and alert-time state

Reuse the additive HTF contract from T-395/T-397:

- htf_snapshot (timeframe, bar open/closed/forming state, HA/EMA values, refresh readiness, source/capture/missing metadata)
- existing signal-bar indicators (ATR and other values already in entry_snapshot)
- TradingView alert_id, cycle_id, alert direction, and alert timestamp

These fields are observational and must not be read by sizing, Guardian, gates or order submission.

## Identical exit and cost model

A random control is valid only if it reuses the strategy's recorded model inputs, not merely the same close timestamp:

- direction, instrument, size/point value and precision
- entry rule (next eligible closed-bar open plus the recorded spread/slippage treatment)
- original stop, TP1/TP2/TP3, and the 40/30/30 leg sizes
- break-even trigger, broker-safe stop clamp semantics, and the bar-order rule when stop and target occur in one bar
- bid/ask side used to trigger each exit, tick size, rounding and minimum stop-distance treatment
- commission, financing/overnight and any other recorded costs; if unavailable, retain null and exclude that row from a claimed cost-adjusted comparison
- candle path, first adverse/favourable timestamps, close reason and missing-bar/data-gap status

The control records a fixed random seed, eligibility timestamp, instrument/session/direction matching, and the excluded observed-alert timestamps. It uses the same missing-bar policy and reports data gaps separately. No live broker call, alert, or order is part of this experiment.

## Join to T-342 and reporting

The read-only reconstruction should join by cycle_id first, then alert_id/deal_id and account. It must report:

- count and missingness for every field above
- strategy and random samples with identical eligibility, exit and cost inputs
- per-trade MFE/MAE, P&L and confidence intervals
- winners, losers, refused/blocked alerts and data gaps in separate buckets
- an explicit “no causality claimed” statement when fields are missing or samples are not comparable

Until the fields and identical model are present, the random baseline remains blocked; do not manufacture values or treat T-279 parity as a random control.

## Acceptance and test plan

- A fixture round-trips a complete context through the alert journal, retained entry context and T-342 derived row by cycle_id/alert_id.
- Fixtures cover each section unavailable and verify null plus missing_reason survives.
- A test proves market context is not passed into sizing, Guardian, gates or order submission.
- A read-only schema/normalisation test proves account-specific deals remain separate while shared alert context is equal.
- No alert/order is generated; no broker/API call is required; no control or configuration setting changes.
