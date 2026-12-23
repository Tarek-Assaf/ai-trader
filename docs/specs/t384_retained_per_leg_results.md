# T-384 / A12: retained per-leg result contract

Status: proposal-only, read-only. This document does not change the broker path,
Telegram text, or any trading control.

## Problem

`trade_retention` already keeps one row per closed `deal_id`, including `cycle_id`,
`leg`, `close_price`, `close_reason`, size and P&L. The result alert batches up to
three rows in memory, but the batch's sibling deal IDs are only passed as transient
Telegram metadata. If the process restarts, or one leg is delayed by Capital.com,
there is no durable way to distinguish a complete three-leg cycle from a partial
observation. The entry audit events also do not retain the complete sibling set.

## Contract

Keep one immutable logical result per broker leg, keyed by the broker transaction
`reference` for idempotency and with `deal_id` as the unique position/leg key. The
retained row (or its JSON `lifecycle.result` object until a migration is approved)
must contain these fields:

| Field | Required meaning |
| --- | --- |
| `cycle_id` | Originating TradingView/Tai cycle; nullable only when the entry is genuinely unknown. |
| `account_id` | Stable configured account identifier (`account_01`, `account_02`, ...), never a secret or account number. |
| `account_label` | Owner-facing configured label, such as `01 Main Account`; used only for joins/reporting. |
| `deal_id` | Capital.com deal identifier for this leg. |
| `transaction_reference` | Capital.com closed-transaction reference; unique/idempotency key. |
| `leg` | 1, 2 or 3 from the entry plan; nullable for a non-three-leg/manual position. |
| `leg_count` | Expected leg count from the entry plan (normally 1 or 3). |
| `sibling_deal_ids` | Sorted complete deal set observed at entry for this cycle/account, including this deal. |
| `missing_sibling_deal_ids` | Expected siblings not yet present in broker history/result rows at this observation. |
| `close_reason` | Normalized broker/activity reason (`take profit`, `stop loss`, `closed by ...`, etc.). |
| `close_price` | Executed close level from the nearest activity row; nullable when Capital.com did not provide it. |
| `closed_at` | UTC broker transaction time. |

`cycle_id + account_id` is the join key for a logical trade. `cycle_id +
account_id + leg` identifies the intended leg; `transaction_reference` identifies
the immutable broker close event. `sibling_deal_ids` must be copied to every leg
row (or stored in a separate cycle table with a foreign key) so a delayed or
missing sibling is visible without re-reading Telegram/log text. Never infer a
missing leg as a loss or as a successful close.

## Missing-sibling handling

At result ingestion, derive the expected sibling set from the retained entry plan
and the entry audit rows for the same `cycle_id/account_id`. Persist all expected
IDs and the current `missing_sibling_deal_ids`. A later poll updates the derived
missing list but never overwrites an existing transaction reference or close
fields. If no entry plan exists, retain `sibling_deal_ids=[]` and a diagnostic
`join_status="unknown_entry"`; do not manufacture IDs or prices.

## Fixture-only acceptance checks

1. Three entry fixtures in one cycle/account and three close fixtures produce
   three rows, each with the same cycle/account and the same sorted sibling set,
   correct leg number, close reason and close price.
2. A delayed second/third close leaves those IDs in `missing_sibling_deal_ids`
   until its transaction arrives; it does not change the first leg's P&L.
3. Replaying the same transaction reference is idempotent and creates no second
   row or Telegram result.
4. A one-leg entry has `leg_count=1` and an empty sibling list; a close without a
   matching entry remains explicitly unknown rather than being joined by symbol
   or timestamp alone.

All checks use recorded JSON fixtures and an in-memory database. No broker request,
test alert, order, risk/gate/pause/kill change, or live/demo setting is allowed.
