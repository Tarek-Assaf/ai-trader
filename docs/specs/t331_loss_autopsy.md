# T-331: loss autopsy, the agent studies every lost trade

Owner request (2026-12-14): the bot studies every lost deal: how it became a loss, the variables, and the indicators
involved. This is Part D (lessons loop) of `docs/specs/market_understanding.md`, made concrete.

## Safety
Read-only research. Reads the audit log, trade results and the candle lake. Never edits strategy settings, risk, gates,
caps, pause/kill, demo/live or broker state, and never sends an order. Findings are lessons and proposals only; a change to
a strategy goes through T-328 (owner accepts or refuses) and the normal build, test, Gate 1 path. Numbers come from
computed fields; an LLM may only phrase the autopsy from those fields, never invent a figure.

## Input
Every closed demo trade on both accounts since the ledger began (audit_log plus trade_result joined by deal), including
winners (needed as the comparison group; studying only losers finds patterns that winners share too). Candles: recorded
1m bid/ask bars, resampled to 3m and 5m. Alert levels (entry, stop, TP1/TP2/TP3) from the recorded alert.

## Per-trade autopsy record (deterministic code)
1. Facts: account, instrument, direction, alert time, entry time and price, fill slippage and spread at entry, stop and target
   levels, planned risk in points, close time and price, result in points and currency, close reason.
2. Path: maximum favourable and adverse move (in points and in R), time to MFE, time to the close, which targets were reached
   and when, stop-move events (requested, deferred, accepted, new level), bars held.
3. Context at the signal bar (no look-ahead): EMA9/21/50 values and slopes, price distance to each in ATR, session VWAP and
   anchored VWAP distance, RSI, ADX with +DI/-DI, ATR and its percentile over 20 days, Bollinger position, spread, hour,
   session, day of week, minutes since the session open, distance to the prior-day and prior-session high/low, recent
   structure events from the concept library (BOS/CHoCH, sweeps, fair-value gaps, displacement), scheduled-release proximity.
4. Loss cause label from fixed rules (more than one label allowed, each with the numbers that triggered it):
   - stopped before TP1 with no meaningful favourable move (immediate rejection);
   - reached a target, then reversed through the stop (stop not moved, deferred, or too far);
   - against the higher-timeframe trend; entry at a range extreme; entry in a volatility spike or just after one;
   - cost-driven (spread plus slippage at least X% of planned risk, X set in the spec by the owner's default 20%);
   - late entry (alert-to-fill drift above one tenth of the planned risk);
   - session or time-of-day outlier; news window.
5. Plain-language card: three sentences from the fields above.

## Pattern study across all trades
1. Compare losers with winners on every variable above (effect size and a shuffled-label control; report counts always).
2. Compare the entries with random entries in the same session and direction (the market-study control) to see whether the
   entry itself carries information.
3. Rank labels by total points lost and by frequency; show per account and per instrument.
4. State the sample size next to every claim. Below 30 trades per group the finding is marked "too few to trust".
5. Output `lessons.json` (readable by chat and the discovery agent) with: pattern, evidence counts, years/dates covered,
   and the suggested test to run next. A lesson may only suggest a study or a proposal; it never changes a setting.

## Chat and reports
`/lessons` and natural questions ("why did the 04:36 trade lose?", "what do my losers have in common?") answer from the
autopsy records and `lessons.json` through the T-324 file-backed path. The weekly report gets a short losers section.
Telegram message for each closed losing trade is out of scope for now (noise); the card is available on request.

## Acceptance
- Tests on hand-made trades and candles for each label (including a trade that hit TP1 then stopped, a deferred stop-to-entry,
  a cost-driven loss, a late entry), no-look-ahead test for the context variables, and a planted-pattern test (losers that
  all enter at a range extreme are found; an irrelevant variable is not reported).
- A report for the existing demo trades with counts per label, both accounts, and the winners comparison; run read-only in a
  limited container, never in the trading container.
- No import of this module from core or execution; no write to config or the broker.

## Order
After the TP1 validation note (20261214-0955Z) and the T-324 fixes; before T-328, since the autopsy is the first lessons source.
