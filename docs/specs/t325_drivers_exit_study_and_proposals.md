# T-325 to T-328: exit study, market drivers, and strategy proposals with evidence

Owner requests (2026-12-10): (1) the agent proposes strategies with the evidence that the analysis works; the owner
accepts or refuses; (2) implement and test what was discussed (EMA9 / VWAP entries, exit on flip or stop, 108-minute
time exit); (3) the agent studies the whole market and says which variables drive rises and falls.

## Safety (unchanged, and it shapes how "the agent proposes code" works)
- No LLM-written code runs in core or execution, and the LLM never gets broker access. So a proposal is a declarative
  strategy description in the lab's existing spec format, plus a code sketch for humans to read that is never executed.
- Accept does not mean trade. Accept moves a proposal into the existing pipeline: builder implements it by pull request,
  lab tests, Gate 1, then paper/demo. The owner's accept or refuse is recorded with the date.
- Research only: nothing here edits `config/risk.yaml`, gates, caps, pause/kill or demo/live settings.

## T-325: exit study (finishes the owner's trade model)
Builds on the T-323 harness. For every NSXUSD/XAUUSD 3m and 5m entry row that survives or is tentative:
1. Excursions: distribution of maximum favourable and maximum adverse move after entry (in ATR) over 36 and 108 minutes,
   long and short separately, by year.
2. Exits compared on the same entries: flip exit, stop at the rejected level (S1), stop at entry price (S2), fixed time
   exits at 18, 36, 54, 108 minutes, and 1R/2R targets. Costs at 4 and 6 points. Selection years 2020-2023, sealed
   holdout 2024-2025 reported once.
3. The report states which exit is best on the selection years, how it did on the holdout, and says plainly when no
   exit makes the entry profitable.
Acceptance: tests for every exit rule on hand-made candles (gap through stop, same-bar stop and flip, end of day cap);
report file under `docs/evidence/`; no config change.

## T-326: market drivers study, phase 1 (data we already have)
Question: which variables explain whether the next 30, 60 and 180 minutes go up or down, and how big are their effects.
1. Variables from price alone: session and hour, day of week, overnight gap, prior-day range and close position,
   realised volatility regime, distance from VWAP/EMAs, trend strength, time since the last high/low, opening range
   break, previous move size. Calendar variables: scheduled-release days and times (FOMC, CPI, jobs report), options
   expiry days, month end.
2. Methods: (a) event-study tables for each variable (as in the market study, with costs and a shuffled-time control);
   (b) a walk-forward model (train on past years, test on the next year only) to measure how much any combination
   explains, using an interpretable model, with permutation importance on the test years; (c) stability by year.
3. Output: ranked list of variables with effect size, the years it held, and what share of direction or size of the move
   it explains. Wording rule: "associated with" unless it is a scheduled release studied as an event; never "causes"
   without that. If the explained share is close to zero, say so.
Acceptance: no look-ahead tests for each variable; planted-effect test (the model finds a planted driver and ignores a
random one); results file the chat can read.

## T-327: market drivers study, phase 2 (outside data; owner decisions needed)
Candidates: rates and yields, dollar index, volatility index, oil, gold/Nasdaq relation, mega-cap earnings dates,
economic calendar with consensus versus actual, news history. Codex first checks, read-only, which free sources the VM
can reach and what history each gives; Claude writes the findings as a question for the owner with a recommendation.
Keys, if any, are put in the environment by the owner, never in chat, code, logs or notes. Nothing is added until the
owner chooses sources. Same methods as T-326, with release surprise (actual minus expected) as the main test.

## T-328: proposals with an evidence pack
1. A proposal is a file under `proposals/` (research folder, not imported by core or execution) holding: plain-language
   description, the declarative spec, a code sketch for humans, and the evidence pack.
2. Evidence pack: definition and data window; event counts; reaction after cost versus control; per-year table;
   selection-versus-holdout results; cost sensitivity at 4 and 6 points; exit study result; drivers context (which
   sessions and conditions it works in); charts of example trades including losers; what was not tested; verdict.
3. The discovery agent produces proposals only from rows that pass the study rules. Failed ideas are stored too, with
   the reason, so the agent does not retest them.
4. Owner interface: Telegram message with a summary and Accept / Refuse / Ask-more buttons (buttons only record a
   decision; they never start trading). Chat can answer "why did you propose this" from the evidence pack (T-324).
Acceptance: a proposal built from a planted-edge series contains every evidence item; a proposal cannot be created for
a row that fails the rules; an Accept creates a task entry request, not an order path; tests show no import of
`proposals/` from core or execution.

## Order
Finish T-323 run and review first, then T-325, T-326, T-324, T-328; T-327 waits for the owner's source decision.
Deploy only by Codex, without cutting a running discovery cycle short.
