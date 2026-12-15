# T-331 loss autopsy intake (read-only)

- **Run:** 2026-12-15 14:18 UTC (17:18 Riyadh)
- **Guest:** ESXi Ubuntu at `192.168.255.1`; former `192.168.187.50` was not queried.
- **Mode:** paper/demo; live trading disabled. No alert, order, risk, pause/kill, or broker setting was changed.

## Deterministic retained data

The live guest audit stores `trade_result`, `entry`, `risk.decision`, and `broker_refused` events in separate databases. Counts below are direct SQL aggregates over `audit_log`; they are not a replay and contain no look-ahead.

| Window | Main account (`trader`) | Account 02 (`trader_02`) |
|---|---:|---:|
| Trade results, last 48h | 12 (10 stop loss, 2 take profit) | 5 (5 stop loss, 0 take profit) |
| Realized result in those rows | -$12.42 (10 losses -$256.82, 2 wins +$244.40) | -$117.30 (5 losses) |
| Trade results, last 24h | 6 (all stop loss) | 5 (all stop loss) |
| Realized result, last 24h | -$124.60 | -$117.30 |

The two databases each recorded one broker refusal at 2026-12-15 01:06 UTC with sanitized broker code `error.invalid.stoploss.maxvalue`; no credentials or full payloads were read. Both databases have no current rows in their persisted `positions` tables at the check time, and both per-account `tai_demo_positions*.json` files report `positions: {}`. Therefore there was no open demo position for which a broker-side stop needed confirmation during this check.

The main database had 14 trade-intents and 0 fills in the last 48 hours; Account 02 had 7 trade-intents and 0 fills. The broker-visible outcome is represented by the audit `trade_result` rows, not by the empty local `fills` table.

## Retained-data blocker

The current audit rows do not retain the deal/cycle join, alert plan levels, entry/exit prices, candle lake, or indicator snapshot needed for per-trade MFE/MAE, target timing, spread/slippage, no-look-ahead context, or a winner-vs-loser variable study. The existing backup loop has recent main dumps (for example `/home/tassaf/ai-trader/workspace/backups/trader-20261215T141037Z-1609.dump`), but `/home/tassaf/ai-trader/workspace/backups/accounts/` is empty and the `backup/state` branch has no `trader_02` dump/account artifact. A one-off Account 02 dump was confirmed possible in `/tmp` but was not treated as a persisted backup.

Accordingly, this report makes only the fixed-rule labels available from retained fields: `stop_loss`, `take_profit`, and `broker_refused_invalid_stoploss_maxvalue`. It does **not** invent indicator, price-path, MFE/MAE, or winners-comparison claims. T-331's full per-trade autopsy remains blocked until the recorder retains those fields for both databases; the next study should begin after that retention is verified.

## Runtime validation

At the same read-only check: image `ghcr.io/tarek-assaf/ai-trader:afa19c565ad046366e0086bf6d9e458538f96b66`, `ai-trader` and `ai-ngrok` restart counts 0, `/health` healthy, DB/Redis reachable, recorder healthy, market tradeable, feed not stalled, and last backup age 198 seconds. No test alert or order was sent.
