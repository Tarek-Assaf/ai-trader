# T-351 EMA9 × VWAP-volume short shadow evaluation

## Scope and boundary

This is a read-only evaluation of the research candidate `ema9_vwap_volume_short` in the retained T-336 shadow book. No alert, order, broker write, deployment, gate, risk, spend-cap, pause/kill or live/demo setting was changed.

## Retained UTC evidence

- GOLD shadow JSONL: `/home/tassaf/ai-trader/workspace/state/t336_shadow/GOLD.jsonl`; retained entry-bar range `2026-12-21T05:03:00Z` through `2026-12-24T15:45:00Z` (last recorded bar `2026-12-24T18:30:00Z`). The daily card generated at `2026-12-25T03:36Z` reports 13 shadow-only rows and zero matched TradingView rows.
- US100 shadow JSONL: `/home/tassaf/ai-trader/workspace/state/t336_shadow/US100.jsonl`; retained entry-bar range `2026-12-18T01:39:00Z` through `2026-12-24T08:00:00Z` (last recorded bar `2026-12-24T08:09:00Z`). The daily card generated at `2026-12-25T03:36Z` reports 8 shadow-only rows and zero matched TradingView rows.
- Daily cards: `/home/tassaf/ai-trader/workspace/state/t336_shadow/GOLD_daily.md` and `US100_daily.md` both retain the candidate as `blocked`.
- Historical proxy artifact: `docs/evidence/t337_volume_summary.md` / `.json`; it uses HistData NSXUSD joined to Alpaca QQQ volume proxy, not Capital.com instrument volume.

## Result

There are zero live T-336 rows attributable to `ema9_vwap_volume_short`. The candidate cannot be evaluated as an executable shadow rule because its research proposal has no validated stop/exit and the live Capital.com bar does not carry the QQQ proxy volume required by the rule. The proxy screen is not a promotion or trading authorization. Missing validated fields remain explicit; no values were inferred.
