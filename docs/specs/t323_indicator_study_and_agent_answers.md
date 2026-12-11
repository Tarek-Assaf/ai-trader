# T-323 and T-324: the agent studies indicators itself, and the owner can ask it what it learned

Owner request (2026-12-09): the agent must not rely on hard-coded indicator checks. He wants to ask it in plain language
whether it tested VWAP and EMA 9, and what it learned. Today the indicator list and the miner templates are written by
us; the market study (Part C) measures price-structure concepts only. This spec finishes Part C2 and builds Part E.

## Safety (unchanged)
Research and read-only. No broker access, no change to `config/risk.yaml`, gates, AI caps, pause/kill or demo/live
settings. No LLM-written code in core or execution. The LLM never writes numbers: figures in answers come from files.

## T-323: indicator reaction study (finishes Part C2)
1. Indicator events, computed by the existing indicator code, stamped at the bar where they become known (no look-ahead):
   price crosses session VWAP (up, down); price crosses EMA(p) for each p in a grid (5, 9, 13, 21, 34, 50, 100, 200);
   EMA(a) crosses EMA(b) for pairs from that grid with a < b; RSI leaves 30/70 zones; Bollinger band touch and close
   outside; ADX above/below 20/25 with +DI/-DI cross; and the owner's hypothesis (2026-12-09): EMA(p) crosses session VWAP
   in both directions (`ema_vwap_cross_up_9`, `ema_vwap_cross_down_9`, and the same for the rest of the grid), reported
   separately by session (Asia, London, New York open, New York afternoon). Each event has a name that contains its parameters, for example
   `ema_cross_up_9_21`.
2. Reuse `market_study.reactions(...)`: horizons (6, 12, 36), costs, shuffled-time control, per-year consistency, and the
   same survival rule (>=40 events, z >= 2.5, mean > 0 after costs, >= 4 positive years of >= 5 measured). Add a
   multiple-testing guard: with N event definitions tested, require z >= 2.5 + the Bonferroni adjustment for N, or report
   the survivor as "tentative".
3. Do not drop failures. Store every tested event with its numbers and its verdict (survives, tentative, noise) in
   `market_study.json` next to the concept reactions, with `tested_at` and the data window.
4. The idea step and the miner receive survivors and the list of tested-and-noise events, and cite them. The miner may
   build a strategy from a surviving indicator event with its tested parameters; it may not use noise events as a basis.
   Existing templates stay as a fallback and are labelled `origin=template`, new ones `origin=study`.
5. Owner hypothesis check: the report must show the `ema_vwap_cross_*_9` rows first for both markets and both
   timeframes, with counts, after-cost reaction, control, years positive and verdict, and say so plainly if it is noise.
6. Acceptance: tests prove no look-ahead for each indicator event; a planted-drift series makes the planted event
   survive and the others noise; the study table lists `session_vwap` and `ema` 9 events for NSXUSD and XAUUSD on 3m and
   5m; a study-origin strategy appears in the miner output with its cited event name; nothing under `config/` changes.

## T-324: ask the agent what it learned (Part E, first slice)
1. New read-only chat intent `knowledge_question` (and `learning_question`) in `ChatRouter`. The model only classifies;
   it extracts `topic` (an indicator or concept name, or "recent").
2. A read-only handler reads, in this order: `market_study.json`, the latest discovery report, the year board file, and
   the lessons file when it exists. It answers in plain text from those files, names each source and its date, and says
   plainly "I have not tested that" when the name is absent. Example: "Did you test VWAP and EMA 9?" -> lists the VWAP and
   EMA 9 events tested, counts, verdicts (survives / tentative / noise), years positive, and which strategies cite them.
3. A second handler answers general trading questions ("what is a fair value gap") from the concept library
   definitions and a fixed glossary file; it says when a term is not in the glossary. No account data, no advice.
4. Mock provider path unchanged; control words never reach the LLM; LLM error gives the existing "limited right now" reply.
5. Acceptance: tests for each intent and for the "not tested" reply; a test that a numbers-bearing answer comes only from
   file content (the LLM output is not used for figures); no broker, order or settings access; no secrets logged.

## Order
T-323 first (so there is something to answer from), then T-324. T-322 packaging stays ahead of both. Deploy only by
Codex, without cutting a running discovery cycle short.

## T-323 addendum (owner request 2026-12-09, from a video he shared): rejection at VWAP / EMA9, run first
Rule as shown on screen: long if a candle wicks or rejects on top of VWAP or the EMA9 while the trend is continuous;
short if it wicks or rejects under them. It is a pullback-and-reject rule, not a cross. Vendor backtest figures in the
video are not evidence; only our measurement counts.
1. Definitions (coded, fixed, no look-ahead, stamped at the closing bar of the rejecting candle):
   - level L is session VWAP, anchored VWAP (restarts at the New York open, 09:30 ET) or EMA(9);
   - uptrend: close above EMA(21) and EMA(21) slope > 0 over the last 10 bars (downtrend mirrored); also test a second
     trend definition (price on one side of VWAP for the last 10 bars) and report both;
   - long rejection: bar low <= L (wick touches) and close > L and close > open; short mirrored; also record a variant
     that requires the previous bar to have closed on the trend side of L.
   Event names: `reject_up_ema9`, `reject_down_ema9`, `reject_up_vwap`, `reject_down_vwap`, `reject_up_avwap`,
   `reject_down_avwap`, with a `_trend2` suffix for the second trend definition.
2. Reaction measured as for every other event (horizons 6, 12, 36 bars, after costs, shuffled-time control, per-year
   consistency, multiple-testing guard). Also simulate the plain trade: enter at next open, stop beyond the rejecting
   candle's wick, target 1R/2R, and report PF, trades and net after the lab's pessimistic costs by year.
3. Report these rows, and the owner's cross rows (`ema_vwap_cross_*_9`), first, for NSXUSD and XAUUSD on 3m and 5m,
   by session, with verdict survives / tentative / noise. State plainly if everything is noise.
4. Priority: build this slice before the rest of the grid so the owner gets an answer early. Read-only research; no
   deploy during a running discovery cycle; no change under `config/`.

## T-323 addendum 2 (2026-12-10): HistData has no volume
HistData documents volume as unavailable and the importer keeps it at 0, so `session_vwap` and an anchored VWAP return
no value on this history and produce no events. Zero events here is "not measured", never "noise".
1. For the study only, use an equal-weight session average of typical price (each bar weight 1) in place of VWAP, with the
   same resets: 00:00 UTC for the session line, 09:30 New York for the anchored line. Do not change `session_vwap`.
2. Name these levels `vwap_eq` and `avwap_eq` (`reject_up_vwap_eq`, `reject_down_avwap_eq`, `ema_vwap_eq_cross_up_9`).
   These names replace the `vwap`, `avwap` and `ema_vwap_cross_*` names above.
3. Every result file and every answer states: "HistData has no volume: this is an equal-weight average, not true VWAP."
4. A test feeds zero-volume bars and shows that the `vwap_eq`, `avwap_eq` and cross events still appear.

## T-323 addendum 3 (2026-12-10): compare each session with itself
Review finding (V-694). `market_study.reactions` splits T-323 events by session but draws the shuffled-time control from
bars at all hours. Costs measured in ATRs differ a lot between quiet and busy hours, so the comparison is unfair. On
synthetic bars with no edge (random walk, high volatility 17:00-21:00 UTC, 3000 random events in those hours, cost 4
points) the code reports z = 10.3 at 6 bars and 5.5 at 12 bars.
1. For a group with a session other than `all`, draw the control only from valid bars of that same session. Groups with
   session `all` are unchanged.
2. Test: the synthetic no-edge case above gives z below 2.5 at every horizon; the planted-drift test still passes.
3. Rerun the four first-slice runs read-only and replace `control`, `z` and `verdict` for the session rows. Mean after
   cost and the plain-trade tables do not depend on the control. Until then no session verdict counts, and the three
   NSXUSD "survivors" are unproven.
4. Merge this before the next deploy: `Reaction.survives` feeds the idea step, and the weekly study runs these events.
5. When storing verdicts (item 3 of T-323), compute them in repository code with a test, not in a one-off script.

## T-323 addendum 4 (2026-12-10): study windows and trade model (review of PR 808, V-695)
These are rules for this read-only study only. No gate in `config/` changes.
1. Selection window 2020-2023 (4 years): `survives` / `tentative` need at least 40 events, mean after cost above 0,
   z at or above the threshold, all 4 years measured and at least 3 positive. `survives` uses the multiple-testing
   threshold (2.5 + sqrt(2 ln N)); `tentative` uses 2.5.
2. Check window 2024-2025: rows are chosen on 2020-2023 only. A chosen row holds up only if its mean after cost is
   above 0 in both 2024 and 2025. No z rule here.
3. Warm-up bars set up the indicators only. They give no events, no controls and no measured year.
4. Load every non-sealed bar of 2020-2025. Do not apply the 80% train cut (it removes the check window). The sealed
   holdout stays excluded. Each output states the first and last bar time used. Any strategy later made from these
   rows is `origin=study` and its record says 2024-2025 was already looked at.
5. Owner exit model: a stop fills at the stop price, or at the bar open if the bar opens beyond it. S2 (entry price
   as stop) is armed from the bar after the entry bar. The rejection flip compares each close with the line's value
   on that bar, not the value frozen at the signal. Trades skipped because the next open is already beyond the S1
   stop are counted in the output.
6. The output also holds the plain-trade 1R and 2R tables by year at costs 4 and 6, and `minutes_after` =
   bars x timeframe.

## T-323 addendum 5 (2026-12-11): costs are per instrument; remaining work is T-329
The "costs 4 and 6" in addendum 4 and the later run notes are NSXUSD figures (modelled round trip, then +50%). XAUUSD is
studied at 1.6 and 2.4 points. T-323 is closed as the first slice (V-713, Q-089); T-329 carries the gold rerun and the
rest of the grid in items 1, 3, 4 and 6 above. No gate or cost in `config/` changes.
