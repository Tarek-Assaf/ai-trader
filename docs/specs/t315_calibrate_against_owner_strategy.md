# T-315: calibrate the lab against the owner's working strategy

Owner concern (2026-12-07): the discovery agent finds nothing, while the owner's own Tai Smart Filter
strategy, driven by TradingView alerts on the Capital.com demo accounts, trades and earns. If the
lab calls a strategy that earns on demo "failed", the lab (costs, data, gates or search) is miscalibrated.
Written by Claude; the hand-off entry follows on my next turn.

Read-only for Codex. No gate, risk, budget, pause, kill or order change; no test alert.

1. Demo ledger report. For every closed trade that came from a TradingView alert, per account and per market
   (NAS100/US100, Gold) since 2026-10-29: trades, wins, win rate, profit factor, net P&L in account currency
   and in R where known, average win and loss, largest loss, TP1/TP2/TP3 hit counts, days covered and open
   positions. State plainly which trades came from alerts and which did not. Include the actual spread and
   slippage paid per trade next to the lab's assumed costs (NSXUSD 2.0 + 1.0 points, XAUUSD 0.8 + 0.4).
2. Same strategy through the lab. Run the Tai port (T-162/T-166, 3m NSXUSD and XAUUSD) and the demo alert
   times through the year-by-year board logic for the overlapping period, with the lab's pessimistic costs and
   again with the measured demo costs. Report trades, PF, net per year and per month for both.
3. Verdict, in numbers: (a) does the lab agree with the demo ledger on sign and size of profit? (b) if not, which
   input differs (costs, entry timing, exits, instrument feed NQ futures vs NSXUSD CFD, position management)?
4. Report the size of the sample and its confidence: with N trades and the observed win rate, the 95%
   interval of the true win rate and of PF, so we do not over-read a short run.
5. Do not tune the strategy or the gates. Claude decides the changes from this report.

## T-316 (follows T-315): grow strategies from a strategy that already earns

Owner direction (2026-12-07): the owner's own strategy trades about 15 times a week and is profitable, so
the agent should start from what is known to work instead of searching blindly. Blind mutation produced
0 Gate 1 passes in 424 attempts per timeframe (docs/evidence/t134_round_c_summary.json) and a year board of
near-copies with no pass.

1. Treat the working strategy as the seed. From the T-315 ledger take every alert-driven demo trade (time,
   market, side, entry, stop, targets, result, bars around it) and describe in plain facts what the entries
   have in common (session, trend filter, volatility, distance to levels, time of day, day of week).
2. Generate variants around it, not random strategies: other timeframes (1m, 3m, 5m, 15m), the second market,
   alternative exit management (one target, two, three, break-even rules, trailing), session filters and
   stricter or looser filters. Cap at the lab's 5 conditions and 4 parameters.
3. Judge each variant with the same costs and gates as everything else (Gate 1 stays as written; nothing is
   loosened), and report per year how it behaves (year board). A variant that improves on the seed in the lab
   and in the recorded forward demo data is a candidate for paper; nothing goes live.
4. Report which part of the seed's edge the variants confirm (filters, times, exits) so the owner can compare it
   with his own reasoning. No broker, order, alert, gate, risk or budget change.
