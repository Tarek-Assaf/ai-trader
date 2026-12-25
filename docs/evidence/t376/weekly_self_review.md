# T-376 weekly self-review

Generated read-only at `2026-12-25T15:28:01Z` from online main and the active ESXi guest `192.168.255.1`.

## Scope and limitation

The newest retained closed-trade window is `2026-12-21T12:39:07Z` through `2026-12-22T04:06:07Z` (T-350). No newer retained closed-trade rows were available, so this report does not claim a current-week P&L, winner/loss count, or current-week refusal count.

## What the retained trade evidence says

T-350 records 29 retained trades per account in that older window: 5 winners and 24 losers, with realized P&L of `-$223.59` per account. Fixed labels are 24 `stop_loss`, 5 `take_profit`; target counts are TP1=5, TP2=3, TP3=1. These are retained labels, not a causal claim.

T-331's older 48-hour intake recorded one sanitized `error.invalid.stoploss.maxvalue` refusal for each account. No current-week refusal count is available.

## Parity and shadow book

The T-336 card at `2026-12-22T13:35Z` shows US100: 0 matched, 0 alert-only, 3 shadow-only; GOLD: 0 matched, 0 alert-only, 1 shadow-only. No TradingView alerts were present in that card window, so no alert-to-shadow parity conclusion is made.

## Discovery and provider spend

T-375 now persists the discovery planner input, selected studies, provider/fallback result and explicit study-window availability. No current runtime cycle report or provider-spend ledger was retained in the reviewed evidence, so spend is **unavailable**, not zero.

## Backup and runtime health

At `2026-12-25T15:28:01Z`, ESXi health was healthy, paper/demo, live disabled, DB/Redis reachable, DNS resolved, and both `ai-trader` and `ai-ngrok` were running with zero restarts. The broker reported `CLOSED,CLOSED`, `expected_open=false`, no feed stall and zero rejected candles; the stale bar age is therefore normal for the closed holiday market. Local backup age was 288 seconds. Off-box backup freshness remains degraded/unverified because G3a found missing destination credentials and nightly markers ending on 2026-12-16; no secret was read or requested.

## Open items and next studies

- Q-099: owner must provide backup credentials before off-box uploads can resume.
- T-320, T-321 and T-364: await natural market-open alert/close evidence.
- Refresh this review when a newer retained closed-trade window exists; do not backfill or infer missing fields.

No alert or order was created. No gate, risk, spend cap, pause/kill, demo/live, broker or deployment setting changed.
