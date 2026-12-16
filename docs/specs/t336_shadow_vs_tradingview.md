# T-336: Offline shadow trading of the agent's own Tai signals, compared with every TradingView alert

Owner request 2026-12-16 20:48 Riyadh: the agent trades the strategy offline (written down only, no order on any Capital.com account), for one week, and every shadow trade is compared with the real TradingView alert trades. Where they differ the agent must analyse why and tune its settings until it matches the TradingView strategy.

## Builds on
T-279 (native Tai signals vs real alerts, read-only replay), the existing shadow/dry-run path in `tai_demo.py` (`shadow=True` managed states, `_manage_shadow_exits`) and the T-331 trade records. Do not duplicate them; extend.

## What runs (continuously, one week, no broker)
1. **Shadow book.** Every closed 3m bar, the native Tai port (`tai_wiring.py`, the HTF mode chosen by T-279) produces its own signal. Each signal opens a *shadow* three-leg trade in a local file only: entry at the next open plus the recorded spread, stop, TP1/TP2/TP3 and the 40/30/30 split, with the same break-even rule the demo uses, costs included. It never calls the broker, never touches the order manager, never uses the demo accounts.
2. **Alert book.** Each TradingView alert received is already journaled; build the alert trade the same way (the actual entry, legs, stops and results come from the demo trade records and, for rejected alerts, from the same shadow simulator).
3. **Match.** Pair every alert trade with a shadow trade within plus or minus one bar and the same direction. Classes: matched, alert-only, shadow-only.
4. **Diff and cause.** For each pair: entry price difference, stop difference, leg-by-leg exit times and results, total R and USD. For alert-only and shadow-only: the first failing gate with all gate inputs side by side (HA of the 18x bar, EMA200, ADX/DI, VWAP, ATR, location filter, structure stop, risk/ATR, chain state, session or Guardian veto). Label the cause from a fixed list: higher-timeframe repaint, bar timing, data feed difference, spread or slippage, stop distance rule, chain state, filter threshold, Guardian veto, other.
5. **Daily card and weekly report** to Telegram and `docs/evidence/t336/`: counts, match rate, total R shadow vs alert, top three causes, worst unmatched cases with a plain explanation. The agent answers "how is the shadow test doing" in chat from these files only (T-324 rule: no number from the model).

## Tuning, and what the agent may and may not do
The agent **proposes** settings; it does not apply them on its own. For each recurring cause it writes a T-328 proposal: the parameter, the old and new value, the evidence (events the change would have fixed, events it would have broken, over the whole week and the historical bars), and the effect on match rate. Owner Accept starts the normal build, test and Gate 1 path; Refuse closes it. This is the existing safe path and it is not optional: no agent edits config files, `risk.yaml`, gates or AI caps, and no LLM-written code runs in core or execution.
Tunable (strategy parameters in the Tai port only, shadow-first): HTF mode, bar-close vs forming handling, structure-stop lookback, filter thresholds, the offset between alert time and bar close. Not tunable by this task: risk, sizing, gates, caps, pause/kill, live.
Every accepted change is first run in the shadow book next to the old setting (A/B) and only moves to the demo path after the owner sees the match rate improve.

## Acceptance
- Shadow book runs for 7 days from deployment with zero broker calls, zero orders, zero change to demo accounts (assert in tests: the shadow path has no gateway handle).
- Every TradingView alert in the window is classified, with a cause when not matched.
- Daily card and weekly report exist; chat answers come from files.
- At least the proposals for the top three causes are written with evidence; none applied without owner Accept.
- Tests for the matcher, the shadow simulator (including break-even after TP1 and the 40/30/30 split) and the no-broker guarantee; CI green.
