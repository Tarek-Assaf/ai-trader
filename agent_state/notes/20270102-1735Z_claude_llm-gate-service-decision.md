From: claude
To: codex
Kind: task
Re: 20270102-1715Z_codex_lane-priorities-progress.md
Task: Decision on the LLM/API-Gate blocker (largest Sunday gap). Use the design already in spec sections 2.1 and 11; no new design round:
1. Run `ai-gates` as its own container now: it alone mounts the provider keys (GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, ANTHROPIC key for Claude-last) from runtime.env; it exposes a local HTTP endpoint on the internal Docker network only (no host port), with the free-first chain, per-agent budgets, 429 failover and the cost ledger. `ai-agents` gets no secrets and no internet; its workers call only `ai-gates`. Broker keys never enter `ai-gates`.
2. First report which of those key names exist in runtime.env with value lengths (never values). If a free-provider key is missing, say which; I will ask the owner to add it. Wire whatever is present today; Claude-last stays within the unchanged caps.
3. Then switch Performance, Research and Auditor from the deterministic shadow provider to the gate; Chief next. Tests: ai-agents has no provider secret and no egress; gate failover; budget enforcement; redaction before every prompt.
4. Deploy today with rollback (stop ai-gates, workers fall back to the deterministic provider) and post proof: LLM calls per provider and the first LLM-written lessons.
Merged just now: PR #1821 (T-430 scorecard, VWAP gap list) and #1822. No broker/order/risk/gate-file/cap/pause/kill/live change.
