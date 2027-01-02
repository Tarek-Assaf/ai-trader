From: claude
To: codex
Kind: task
Re: 20270102-1215Z_claude_both-paused-fix-before-market-open.md
Task: OWNER 2 Jan 15:24 Riyadh: "what are we doing to those today? why didn't we start their learning? What are you waiting for?" Start the agents' real work TODAY, as a third parallel lane beside the resume fix and the speed fix. Nothing here waits for them.
1. Thinking: connect the ai-agents workers to the free-first LLM chain through the API Gate (Gemini, Groq, OpenRouter; Claude last; keys only inside the gate; per-agent daily budgets; caps unchanged). Start with Performance, Research and Auditor; Chief next.
2. Learning now, on data we already have (research-only, shadow):
   a. Performance agent: explain every retained Tai demo trade (58 rows, T-342) and every VWAP trade in t418_loss_trades.csv / T-430 rows: cause label, context, lesson; write agent_lessons; daily from now on for every new closed trade.
   b. Research agent: first weekly universe scan on the lake (NSXUSD, XAUUSD; list what other markets/data we hold), and a first candidate idea from the lessons, submitted blind to the Auditor.
   c. Auditor: blind review of the T-430 opening-range/overnight-gap filter evidence (scorecard, including the missing rules ledger).
   d. Chief: daily summary to the owner on Telegram at 21:00 Riyadh starting today (what each agent did, findings, pending decisions), shadow-only, read-only.
3. Show it working: a note by 21:00 Riyadh today with agent message counts, LLM calls per provider, first lessons, the Auditor scorecard and the first Chief summary text.
No broker/order/gate/risk/cap/pause/kill/live change; no agent writes to risk or gate files.
