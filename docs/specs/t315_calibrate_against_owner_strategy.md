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
