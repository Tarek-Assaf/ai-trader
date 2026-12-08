# Spec: the agent understands markets, charts and indicators (not only numbers)

Owner request (2026-12-08): the agent should not copy the owner. It should help and understand everything:
what trading is, how to read charts, how to read and use indicators.

## What exists today
Exact indicators in code, numeric snapshots to analyst prompts, a lab that tests rules on years of candles,
LLMs that propose ideas from papers. No module looks at a chart, and the agent has no written, testable
vocabulary for price-action concepts (liquidity sweeps, fair value gaps, order blocks, Wyckoff phases, market
structure). Its ideas come from papers and mutations, not from studying how the market moves.

## Safety (unchanged, applies to every part below)
LLM-side modules never get broker access, never edit risk or gate files, never run LLM-written code in
core/execution, never route stop requests. Everything the agent "sees or understands" stays in research until a
rule written from it passes the same gates (year board, Gate 1, sealed holdout, paper). Vision output is a
hypothesis, never a signal. Costs stay inside the existing AI caps; free tiers first.

## Part A: concept library (coded, testable definitions)
`src/trader/analysis/concepts/`: one pure function per concept, input candles, output labelled events
with bar index and a numeric strength. First set: swing highs/lows and market structure (HH/HL/LH/LL, break of
structure, change of character), liquidity sweep of prior-day/session/swing highs and lows, fair value gap,
order block (last opposite candle before a displacement), displacement candle, range/compression and expansion,
Wyckoff-style accumulation/distribution range with spring and upthrust, session opens and killzones, opening range,
equal highs/lows. Each concept ships with a doc string defining it precisely and unit tests on hand-built candles.
Acceptance: every concept has tests with positive and negative examples; labels are deterministic; no look-ahead
(a label at bar t uses only bars up to t, test proves it).

## Part B: chart reading by a vision model (research only)
`src/trader/research/chart_reader.py`: render a window of candles with chosen indicators to an image
(`trader/viz`), send it to a vision-capable model (Gemini first, then others in the free chain), ask it to name
the concepts it sees with bar positions. Compare every answer with Part A's labels on the same window.
Acceptance: agreement report (precision/recall per concept) on at least 500 windows across NSXUSD and XAUUSD;
a model/prompt only becomes a hypothesis source if it beats a random-label baseline on that report.
Budget line in the report. The reader never sees live account data.

## Part C: study the market, not only the papers
`src/trader/discovery/study_moves.py`: find the large moves in history (e.g. top decile of day/session ranges),
collect the concept labels and indicator states in the hours before each, and report which concepts precede
them more often than chance (with counts, effect size and a shuffled-label control). The discovery agent's idea
step receives this table as evidence, next to its coverage table. Ideas that cite a concept must name it.
Acceptance: report on 2020-2025 per market with control; discovery prompt includes it; two cycles show ideas
with origin "idea" that name concepts and were tested.

### Part C2: what the market did after each indicator and event (owner request, 2026-12-08)
Read all history per market and, for every indicator state and every Part A concept, measure what price did next:
forward return and forward range at 5, 15, 30, 60 and 240 minutes, hit rate, and the spread of outcomes, by session and
by year, against a shuffled-time control and with costs. Output: a ranked table "indicator or concept -> reaction", with
counts and confidence intervals, and a list of reactions that hold in at least 4 of 6 years. Also tag moves with
scheduled events (FOMC, CPI, NFP, opening bell) from a dated calendar file and report how often each starts a large move.
The discovery agent builds strategies from the reactions that survive, and cites them. Acceptance: table for NSXUSD and
XAUUSD 2020-2025 with controls; a test proves no look-ahead; the idea step receives the table; findings that do not
beat the control are reported as noise, not used. Price history has no news text, so "what triggered it" is limited to
scheduled events with known times until a news history source is approved by the owner.

## Part D: learn from its own results
After each cycle and after each paper trade day, a review step writes a short lessons file (what worked, what
failed, which concepts were involved, what to try next), stored in discovery memory. Lessons older than 90 days
are marked stale. Acceptance: lessons appear in the next cycle's idea prompt; a test shows a lesson changes the
prompt; no lesson can change gates, risk or caps.

## Part E: ask it anything
The chat agent (natural language) answers "what is X", "why did you take/skip this trade", "show me the chart
with Y marked" using Part A labels and `viz`, citing the labels. It states plainly when it does not know.
Acceptance: five scripted questions answered with chart images and cited labels; no broker calls.

## Part F: trade plans the agent explains (demo/paper only)
For every signal from a strategy that has passed the gates for its stage, the agent publishes a trade plan to the
owner on Telegram and in chat: market, direction, entry, stop, targets, size from `risk/sizing.py` (never from an LLM),
the strategy and the validated evidence behind it (years passed, out-of-sample PF, trades), what would invalidate the
idea, and the current risk used. It also answers "why this position" and "why not" with the Part A labels and a chart.
The plan is executed only through the existing paper/demo path and risk guardian. No profit is promised: the plan shows
the measured record and its uncertainty. Moving any strategy toward live money stays an owner decision.
Acceptance: plans appear for demo signals with every field above; sizing comes only from `risk/sizing.py` (test);
no plan text is generated for a strategy that is not paper-ready; no broker call from the LLM side.

## Order and sizing
A, then C and C2 (cheap, no vision), then F, then B, D, E. Each part is its own task with its own PR. Start with A and C.
Owner's methods of interest (ICT, OSTDV, Wyckoff) are first in the concept list; add more on request.
