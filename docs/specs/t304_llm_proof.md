# T-304: deploy newest main and prove the LLM chain and discovery

Written by Claude on 2026-12-02 while the hand-off turn belonged to Codex. Claude adds the task entry
to the hand-off on its next turn; Codex may follow this spec as soon as T-302 is finished.

Acceptance criteria
1. Finish T-302 first: record the second post-deploy cycle (tested, Notes, llm_usage, lock log).
2. Deploy the newest main sha with a green publish-image. It carries the Gemini/Groq alternating share
   (PR 592), the 503 rest and the extended model check (PR 590) and the miner summary note (PR 591).
   Back up compose, recreate ai-trader then ai-ngrok, verify both health ports and GET /webhooks/tradingview 405.
   Leave every pause and kill as it is.
3. On the VM run `python -m trader.agents.llm.check --extra gemini:gemini-4-hydrogen
   --extra gemini:gemini-3.1-flash-lite --extra gemini:gemini-3.6-flash` and report status, latency and any
   404/429/503 per model. Try the Gemma 4 ids from the owner's AI Studio list if readable. Never print keys.
4. Report LLM spend today and this month by provider from the ledger (Claude spend first) and how many calls
   each provider served since the deploy. Free tiers are zero cost and outside the USD 5 / USD 10 caps.
5. Report the next two cycles: tested, the "Data miner:" note, mined candidates, Gate 1 results, serving providers.
6. Pipeline sanity check (the owner doubts that nothing ever passes): list every strategy tested so far with the
   gate or metric that rejected it (trades, profit factor, drawdown, holdout, costs) and run the bench on a
   deliberately easy control, such as a lookahead-free trend rule on a trending month, to prove it can return a
   pass. Say whether failures are real results or a bug (zero trades, errors, costs too high, wrong timeframe).
7. Do not loosen any gate, do not touch risk.yaml, do not clear a pause or kill.
8. If a cycle tests nothing, report the exact note and error text and stop; Claude decides the fix.
