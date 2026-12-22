# T-342: Offline reconstruction of trade path and indicators (read-only)

Why: the T-331 audit (rev 1068) found 42 closed trades per account in 48 hours (36 stop-loss, 6 take-profit; Main -$234.48, Account 02 -$212.90). `trade_retention.candle_path` is empty and `entry_snapshot` holds only ATR and the signal bar, so MFE/MAE, target timing and winner-vs-loser comparison are blocked.

Approach: rebuild the missing facts AFTER the fact from recorded market data. Do not touch the entry, exit or execution path.

Acceptance criteria
1. A read-only script under `scripts/` or `src/trader/research/` reads closed trades (both accounts) and the recorded 1m/3m/5m candles from the recorder or lake, and writes a derived table or JSON file under `docs/evidence/`. It does not write to `trade_retention`, `audit_log` or any trading table.
2. Per trade: entry-to-exit candle path, MFE, MAE (in points and in R), time to first adverse/favourable move, and indicators computed only from bars closed at or before the signal bar (no look-ahead; a unit test proves it).
3. Report winners vs losers on the fixed labels from `docs/specs/t331_loss_autopsy.md` for both accounts, with sample sizes and an explicit "no causality claimed" line. Trades with missing bars are listed, not guessed.
4. No LLM-written code in core or execution; no config, gate, risk, spend cap, pause/kill or demo/live change; no broker call.
5. Focused tests and `make check` pass in CI.

Out of scope: changing what is persisted at entry time (a later task, only if reconstruction proves insufficient and the owner agrees).
